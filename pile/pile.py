#!/usr/bin/env python3
"""pile — file de travaux pour séparer « la tête » (session Opus) des « mains ».

La tête pose des travaux, puis attend UNE fois ; elle ne surveille rien elle-même.

  pile ajouter [options] "consigne ou commande"     → affiche l'identifiant (ex. p007)
      --agent NOM [--modele M] [--effort E]   agent Claude du projet lancé en fond (claude -p)
      --ow [--rw] [--role capable|rapide]     worker OpenCode gratuit
      --cmd                                   commande shell (banc, simulation, build…)
      --gpu        un seul travail GPU à la fois (bancs, simulations, images)
      --ecrit      un seul travail qui modifie le dépôt à la fois (automatique pour
                   --rw et les agents qui écrivent : implementer, debugger, doc-writer,
                   generaliste, chef-de-chantier)
      --apres ID[,ID]  attendre la fin de ces travaux avant de démarrer
      --nom TEXTE  étiquette lisible ;  --delai S  durée maximale (défaut 2 h, 8 h pour --cmd)
  pile attendre [ID ...]     bloque jusqu'à la fin (défaut : tous les travaux non finis),
                             puis affiche un rapport court par travail. À lancer en tâche
                             de fond (run_in_background) : la tête est réveillée à la fin.
  pile etat                  une ligne par travail récent
  pile rapport ID [--complet]
  pile annuler ID
  pile pause                 aucun nouveau travail ne démarre ; ceux en cours vont jusqu'au bout
  pile pause --quota N       pause automatique dès que le quota de la semaine atteint N %
                             (lu dans .claude/conso/releve.jsonl, tenu à jour par la barre
                             d'état de la session principale) ; « --quota off » retire le seuil
  pile reprendre             lève la pause : les travaux en attente repartent (et retire le
                             seuil de quota s'il est déjà atteint)

Données : .claude/pile/travaux/<id>/ (tache.json, etat, sortie.log, rapport.md).
"""
import fcntl
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[1]
TRAVAUX = ICI / "travaux"
VERROUS = ICI / "verrous"
PAUSE = ICI / "pause"     # présent = pile en pause
SEUIL = ICI / "seuil-quota"   # contient N : pause automatique à N % du quota de la semaine
RELEVE = ICI.parent / "conso" / "releve.jsonl"
AGENTS = RACINE / ".claude" / "agents"
ECRIVAINS = {"implementer", "debugger", "doc-writer", "generaliste", "chef-de-chantier"}
FINAUX = {"fini", "echec", "annule"}
LIGNES_RAPPORT = 40
MAX_REPRISES_QUOTA = 6   # pauses « quota atteint » au plus pour un même travail
MARGE_QUOTA = 120        # secondes ajoutées à l'heure de reprise annoncée


# ---------- outils ----------

# $ par million de tokens : entrée, cache relu, cache écrit, sortie (même table que .claude/conso/bilan.py)
TARIFS = {"opus": (5, 0.5, 6.25, 25), "sonnet": (3, 0.3, 3.75, 15), "haiku": (1, 0.1, 1.25, 5)}


def cout_transcriptions(sessions):
    """Coût en équivalent API d'un travail, sous-agents compris, d'après les transcriptions.
    (« total_cost_usd » de claude -p oublie les agents lancés par l'agent : implementer, reviewer…)
    None si aucune transcription n'est trouvée."""
    dossier = Path.home() / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(RACINE))
    fichiers = []
    for sid in sessions:
        fichiers.append(dossier / f"{sid}.jsonl")
        sous = dossier / sid / "subagents"
        if sous.is_dir():
            fichiers += sorted(sous.glob("*.jsonl"))
    total, vus, trouve = 0.0, set(), False
    for f in fichiers:
        try:
            fh = open(f, errors="replace")
        except OSError:
            continue
        trouve = True
        with fh:
            for l in fh:
                if '"usage"' not in l:
                    continue
                try:
                    e = json.loads(l)
                except ValueError:
                    continue
                m = e.get("message") or {}
                if e.get("type") != "assistant" or not isinstance(m, dict) or not m.get("usage") or m.get("id") in vus:
                    continue
                vus.add(m.get("id"))
                u, mod = m["usage"], m.get("model", "")
                pe, pcr, pcw, ps = next((v for k, v in TARIFS.items() if k in mod), TARIFS["sonnet"])
                total += ((u.get("input_tokens") or 0) * pe + (u.get("cache_read_input_tokens") or 0) * pcr
                          + (u.get("cache_creation_input_tokens") or 0) * pcw + (u.get("output_tokens") or 0) * ps) / 1e6
    return total if trouve else None

def maintenant():
    return time.strftime("%d/%m %H:%M:%S")


def dossier(tid):
    return TRAVAUX / tid


def lire_etat(tid):
    try:
        return (dossier(tid) / "etat").read_text().strip()
    except OSError:
        return "inconnu"


def ecrire_etat(tid, etat):
    (dossier(tid) / "etat").write_text(etat + "\n")


def nouvel_id():
    TRAVAUX.mkdir(parents=True, exist_ok=True)
    with open(ICI / "compteur.lock", "w") as v:
        fcntl.flock(v, fcntl.LOCK_EX)
        f = ICI / "compteur"
        n = int(f.read_text()) + 1 if f.exists() else 1
        f.write_text(str(n))
    return f"p{n:03d}"


def frontmatter(agent):
    """Modèle et effort déclarés dans .claude/agents/<agent>.md."""
    f = AGENTS / f"{agent}.md"
    if not f.exists():
        sys.exit(f"[pile] agent inconnu : {agent} (voir .claude/agents/)")
    tete = f.read_text().split("---")[1]
    val = lambda k: (re.search(rf"^{k}:\s*(\S+)", tete, re.M) or [None, None])[1]
    return val("model"), val("effort")


# ---------- ajouter ----------
def ajouter(args):
    t = {"type": None, "gpu": False, "ecrit": False, "apres": [], "nom": "", "delai": None,
         "rw": False, "role": None, "agent": None, "modele": None, "effort": None}
    reste = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--agent": t["type"], t["agent"] = "agent", args[i + 1]; i += 1
        elif a == "--modele": t["modele"] = args[i + 1]; i += 1
        elif a == "--effort": t["effort"] = args[i + 1]; i += 1
        elif a == "--ow": t["type"] = "ow"
        elif a == "--rw": t["rw"] = True
        elif a == "--role": t["role"] = args[i + 1]; i += 1
        elif a == "--cmd": t["type"] = "cmd"
        elif a == "--gpu": t["gpu"] = True
        elif a == "--ecrit": t["ecrit"] = True
        elif a == "--apres": t["apres"] = [x for x in args[i + 1].split(",") if x]; i += 1
        elif a == "--nom": t["nom"] = args[i + 1]; i += 1
        elif a == "--delai": t["delai"] = int(args[i + 1]); i += 1
        else: reste.append(a)
        i += 1
    if not t["type"] or not reste:
        sys.exit("[pile] usage : pile ajouter (--agent NOM | --ow | --cmd) [options] \"consigne\"")
    t["consigne"] = " ".join(reste)
    if t["type"] == "agent":
        m, e = frontmatter(t["agent"])
        t["modele"] = t["modele"] or m
        t["effort"] = t["effort"] or e
        if t["modele"] and "opus" in t["modele"]:
            sys.exit("[pile] refusé : pas d'Opus dans la pile (réservé à la tête).")
        t["ecrit"] = t["ecrit"] or t["agent"] in ECRIVAINS
    if t["type"] == "ow" and t["rw"]:
        t["ecrit"] = True
    if t["type"] == "cmd":
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hooks"))
        from garde_interface import decider, est_pcd
        avis = decider(t["consigne"], pile=True, sur_pcd=est_pcd())
        if avis:
            sys.exit("[pile] refusé : " + avis[1])
    t["delai"] = t["delai"] or (8 * 3600 if t["type"] == "cmd" else 2 * 3600)
    tid = nouvel_id()
    d = dossier(tid)
    d.mkdir(parents=True)
    t["id"], t["cree"] = tid, maintenant()
    (d / "tache.json").write_text(json.dumps(t, ensure_ascii=False, indent=1))
    ecrire_etat(tid, "en-attente")
    subprocess.Popen([sys.executable, "-I", str(Path(__file__).resolve()), "_executer", tid],
                     cwd=RACINE, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=open(d / "pile-erreurs.log", "w"), start_new_session=True)
    resume = t["agent"] or ("ow" + (" --rw" if t["rw"] else "")) if t["type"] != "cmd" else "cmd"
    drap = " ".join(x for x in ("gpu" if t["gpu"] else "", "écrit" if t["ecrit"] else "",
                                f"après {','.join(t['apres'])}" if t["apres"] else "") if x)
    print(f"{tid}  {resume}{' (' + t['modele'] + ', ' + str(t['effort']) + ')' if t['type'] == 'agent' else ''}"
          f"{'  [' + drap + ']' if drap else ''}  {t['nom'] or t['consigne'][:60]}")


# ---------- exécution (processus détaché) ----------
def executer(tid):
    t = tache(tid)
    d = dossier(tid)
    (d / "pid").write_text(str(os.getpid()))
    # dépendances
    while any(lire_etat(x) not in FINAUX for x in t["apres"]):
        if lire_etat(tid) == "annule":
            return
        time.sleep(5)
    if any(lire_etat(x) != "fini" for x in t["apres"]):
        (d / "rapport.md").write_text(f"Non lancé : un travail préalable ({', '.join(t['apres'])}) a échoué ou été annulé.\n")
        ecrire_etat(tid, "echec")
        return
    VERROUS.mkdir(exist_ok=True)
    verrous = []
    for nom, actif in (("gpu", t["gpu"]), ("ecriture", t["ecrit"])):
        if actif:
            v = open(VERROUS / f"{nom}.lock", "w")
            fcntl.flock(v, fcntl.LOCK_EX)  # attend son tour
            verrous.append(v)
    # Pile en pause : on attend sans démarrer (le travail garde sa place et ses verrous).
    verifier_seuil()
    if PAUSE.exists():
        ecrire_etat(tid, "en-pause")
        while PAUSE.exists():
            if lire_etat(tid) == "annule":
                return
            time.sleep(5)
    if lire_etat(tid) == "annule":
        return
    ecrire_etat(tid, "en-cours")
    t["debut"] = time.time()
    (d / "tache.json").write_text(json.dumps(t, ensure_ascii=False, indent=1))

    # Les agents lancés par la pile ne doivent pas déclencher la reprise automatique de la
    # session de l'utilisateur (hook reprise_quota.py) : on retire tmux de leur environnement.
    env = {k: v for k, v in os.environ.items() if k not in ("TMUX", "TMUX_PANE")}
    env["PILE_TRAVAIL"] = tid
    # L'agent sait s'il tient le verrou GPU (debugger : vrai modèle permis seulement dans ce cas).
    if t["gpu"]:
        env["PILE_GPU"] = "1"
    else:
        env.pop("PILE_GPU", None)
    t["sessions"], t["cout"], t["quotas"] = [], 0.0, 0
    code, motif, rapport = 1, None, ""
    for essai in range(1 + MAX_REPRISES_QUOTA):
        cmd = commande(t, reprise=essai > 0)
        sortie_f = d / ("sortie.log" if essai == 0 else f"sortie-reprise{essai}.log")
        code, motif = lancer(cmd, sortie_f, d, env, t["delai"])
        if lire_etat(tid) == "annule":
            return
        brut = sortie_f.read_text(errors="replace")
        rapport = brut
        if t["type"] == "agent":
            j = dernier_json(brut)
            if j:
                rapport = j.get("result") or brut
                t["cout"] += j.get("total_cost_usd") or 0
                if j.get("session_id") and j["session_id"] not in t["sessions"]:
                    t["sessions"].append(j["session_id"])
                if j.get("is_error"):
                    code = code or 1
            reprise = heure_reprise(brut)
            if code != 0 and reprise and essai < MAX_REPRISES_QUOTA:
                t["quotas"] += 1
                ecrire_etat(tid, "quota")
                (d / "tache.json").write_text(json.dumps(t, ensure_ascii=False, indent=1))
                (d / "rapport.md").write_text(f"{tid} en pause : quota atteint, reprise vers {time.strftime('%H:%M', time.localtime(reprise + MARGE_QUOTA))}.\n")
                while time.time() < reprise + MARGE_QUOTA:
                    if lire_etat(tid) == "annule":
                        return
                    time.sleep(30)
                ecrire_etat(tid, "en-cours")
                continue
        elif t["type"] == "cmd":
            rapport = "\n".join(brut.rstrip().splitlines()[-30:])
        break
    duree = round(time.time() - t["debut"])
    reel = cout_transcriptions(t["sessions"]) if t["sessions"] else None
    if reel:
        t["cout"] = reel
    t["fin"], t["duree"], t["code"] = maintenant(), duree, code
    (d / "tache.json").write_text(json.dumps(t, ensure_ascii=False, indent=1))
    cout = t["cout"]
    entete = (f"{tid} · {t['nom'] or t['type']} · {'fini' if code == 0 else 'ÉCHEC'} · {duree} s"
              + (f" · ~{cout:.3f} $ (équivalent API)" if cout else "")
              + (f" · {t['quotas']} pause(s) quota" if t["quotas"] else ""))
    (d / "rapport.md").write_text(entete + "\n" + (f"Motif : {motif}\n" if motif else "") + rapport.strip() + "\n")
    with open(ICI / "conso.jsonl", "a") as f:
        f.write(json.dumps({"id": tid, "nom": t["nom"], "type": t["type"], "agent": t["agent"],
                            "modele": t["modele"], "effort": t["effort"], "cout_usd": round(cout, 4),
                            "duree_s": duree, "fin": time.strftime("%Y-%m-%dT%H:%M:%S"),
                            "sessions": t["sessions"], "quotas": t["quotas"], "ok": code == 0},
                           ensure_ascii=False) + "\n")
    ecrire_etat(tid, "fini" if code == 0 else "echec")


def commande(t, reprise=False):
    if t["type"] == "agent":
        cmd = ["claude", "-p", "--agent", t["agent"], "--output-format", "json",
               "--permission-mode", "auto"]
        if t["modele"]: cmd += ["--model", t["modele"]]
        if t["effort"]: cmd += ["--effort", t["effort"]]
        if reprise and t["sessions"]:
            # même conversation : l'agent repart de là où le quota l'a coupé
            return cmd + ["--resume", t["sessions"][-1],
                          "Le quota d'utilisation est revenu. Reprends exactement là où tu t'es arrêté, "
                          "termine le travail, puis rends ton rapport final (20 lignes maximum)."]
        return cmd + [t["consigne"] + "\n\n(Travail lancé par la pile, sans humain pour répondre : "
                      "ne pose pas de question, décide raisonnablement et note tes choix. "
                      "Termine par un rapport de 20 lignes maximum.)"]
    if t["type"] == "ow":
        cmd = [str(RACINE / ".claude/opencode-tools/ow")]
        if t["rw"]: cmd.append("--rw")
        if t["role"]: cmd += ["--role", t["role"]]
        return cmd + [t["consigne"]]
    return ["bash", "-c", t["consigne"]]


def lancer(cmd, sortie_f, d, env, delai):
    with open(sortie_f, "w") as sortie:
        p = subprocess.Popen(cmd, cwd=RACINE, stdin=subprocess.DEVNULL, stdout=sortie,
                             stderr=subprocess.STDOUT, start_new_session=True, env=env)
        (d / "pid-travail").write_text(str(p.pid))
        try:
            return p.wait(timeout=delai), None
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGTERM)
            time.sleep(5)
            try: os.killpg(p.pid, signal.SIGKILL)
            except OSError: pass
            return -1, f"délai dépassé ({delai} s)"


def dernier_json(brut):
    """Le résultat de `claude -p --output-format json` (dernier objet JSON de la sortie)."""
    for i in [m.start() for m in re.finditer(r"^\{", brut, re.M)][::-1] or [brut.find("{")]:
        try:
            return json.loads(brut[i:])
        except ValueError:
            continue
    return None


def heure_reprise(texte):
    """Heure (epoch) de fin de quota si la sortie montre une limite d'utilisation atteinte, sinon None."""
    if not re.search(r"hit your .{0,30}limit|usage limit|out of usage credits|rate_limit", texte, re.I):
        return None
    m = re.search(r'"resets_at"\s*:\s*(\d{9,})', texte)
    if m:
        return int(m.group(1))
    m = re.search(r"resets (?:at )?(\d{1,2})(?::(\d\d))?\s*(am|pm)?", texte, re.I)
    if not m:
        return time.time() + 30 * 60  # heure introuvable : on réessaie dans 30 min
    h, mn, ap = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").lower()
    if ap == "pm" and h != 12: h += 12
    if ap == "am" and h == 12: h = 0
    lt = time.localtime()  # le message donne l'heure de Paris, celle de la machine
    cible = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, h, mn, 0, 0, 0, -1))
    return cible if cible > time.time() - 60 else cible + 86400


# ---------- lecture ----------
def quota_semaine():
    """Dernier pourcentage connu du quota de la semaine (barre d'état), ou None."""
    try:
        with open(RELEVE, "rb") as f:
            f.seek(max(0, os.path.getsize(RELEVE) - 4096))
            derniere = f.read().decode(errors="ignore").strip().splitlines()[-1]
        return float(json.loads(derniere)["h7"])
    except (OSError, ValueError, KeyError, IndexError):
        return None


def seuil():
    try:
        return float(SEUIL.read_text().strip())
    except (OSError, ValueError):
        return None


def verifier_seuil():
    """Met la pile en pause si le quota de la semaine a atteint le seuil."""
    s, q = seuil(), quota_semaine()
    if s is not None and q is not None and q >= s and not PAUSE.exists():
        PAUSE.write_text(time.strftime("%d/%m %H:%M") + f" (quota de la semaine à {q:.0f} %, seuil {s:.0f} %)\n")


def recents(n=30):
    if not TRAVAUX.exists():
        return []
    return sorted((p.name for p in TRAVAUX.iterdir() if p.is_dir()), key=lambda x: int(x[1:]))[-n:]


def tache(tid):
    t = json.loads((dossier(tid) / "tache.json").read_text())
    if "cout" not in t:  # travaux d'avant le suivi du coût : on le relit dans l'en-tête du rapport
        try:
            m = re.search(r"~([\d.]+) \$", (dossier(tid) / "rapport.md").read_text().splitlines()[0])
            t["cout"] = float(m.group(1)) if m else 0.0
        except (OSError, IndexError):
            t["cout"] = 0.0
    return t


def ligne(tid):
    t = tache(tid)
    qui = t["agent"] or t["type"]
    cout = f"{t['cout']:6.2f} $" if t.get("cout") else " " * 8
    return f"{tid}  {lire_etat(tid):10}  {qui:20}  {cout}  {t['nom'] or t['consigne'][:60]}"


def afficher_etat():
    ids = recents()
    if PAUSE.exists():
        print(f"[pile] EN PAUSE depuis {PAUSE.read_text().strip()} : « pile reprendre » pour repartir.")
    if seuil() is not None:
        q = quota_semaine()
        print(f"[pile] seuil : pause à {seuil():.0f} % du quota de la semaine (actuel : "
              + (f"{q:.0f} %" if q is not None else "inconnu") + ").")
    if not ids:
        print("[pile] vide."); return
    print("\n".join(ligne(x) for x in ids))
    total = sum(tache(x).get("cout") or 0 for x in ids)
    print(f"Total des {len(ids)} derniers travaux : ~{total:.2f} $ en équivalent API "
          "(agents Claude seulement ; ow et commandes : 0).")


def rapport_court(tid, complet=False):
    f = dossier(tid) / "rapport.md"
    txt = f.read_text() if f.exists() else f"{tid} : pas de rapport ({lire_etat(tid)})."
    lignes = txt.splitlines()
    if not complet and len(lignes) > LIGNES_RAPPORT:
        lignes = lignes[:LIGNES_RAPPORT] + [f"… ({len(lignes) - LIGNES_RAPPORT} lignes de plus : pile rapport {tid} --complet)"]
    return "\n".join(lignes)


def attendre(ids):
    ids = ids or [x for x in recents(200) if lire_etat(x) not in FINAUX]
    if not ids:
        print("[pile] rien à attendre.")
        return
    while any(lire_etat(x) not in FINAUX for x in ids):
        # En pause et plus rien qui tourne : on rend la main au lieu d'attendre indéfiniment.
        if PAUSE.exists() and not any(lire_etat(x) in ("en-cours", "quota") for x in ids):
            print("[pile] en pause : plus rien ne tourne. « pile reprendre » puis « pile attendre ».")
            break
        time.sleep(5)
    for x in ids:
        print(rapport_court(x))
        print("-" * 60)


def annuler(tid):
    ecrire_etat(tid, "annule")
    for f in ("pid-travail", "pid"):
        try:
            os.killpg(int((dossier(tid) / f).read_text()), signal.SIGTERM)
        except (OSError, ValueError):
            pass
    print(f"{tid} annulé.")


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__); return
    c, r = a[0], a[1:]
    if c == "ajouter": ajouter(r)
    elif c == "_executer": executer(r[0])
    elif c == "attendre": attendre(r)
    elif c == "etat": afficher_etat()
    elif c == "rapport": print(rapport_court(r[0], "--complet" in r))
    elif c == "annuler": annuler(r[0])
    elif c == "pause" and r[:1] == ["--quota"]:
        if len(r) < 2:
            print("Usage : pile pause --quota N   (ou --quota off)"); return
        if r[1] == "off":
            SEUIL.unlink(missing_ok=True)
            print("[pile] seuil de quota retiré."); return
        try:
            n = float(r[1].rstrip("%"))
        except ValueError:
            print("Usage : pile pause --quota N   (N en %, ou off)"); return
        SEUIL.write_text(f"{n:g}\n")
        q = quota_semaine()
        print(f"[pile] seuil posé : plus rien ne démarre quand le quota de la semaine atteint {n:g} % "
              f"(actuel : {f'{q:.0f} %' if q is not None else 'inconnu'}). Les travaux en cours vont jusqu'au bout.")
    elif c == "pause":
        PAUSE.write_text(time.strftime("%d/%m %H:%M") + "\n")
        print("[pile] en pause : les travaux en cours vont jusqu'au bout, les autres attendent « pile reprendre ».")
    elif c == "reprendre":
        PAUSE.unlink(missing_ok=True)
        s, q = seuil(), quota_semaine()
        if s is not None and q is not None and q >= s:
            SEUIL.unlink(missing_ok=True)
            print(f"[pile] reprise ; le seuil de {s:g} % était déjà atteint ({q:.0f} %) : il est retiré.")
        else:
            print("[pile] reprise : les travaux en attente repartent.")
    else: print(__doc__)


if __name__ == "__main__":
    main()
