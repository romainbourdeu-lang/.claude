#!/usr/bin/env python3
"""Bilan de consommation Claude sur une période ou une version (sans rien lire dans Claude).

  python3 -I .claude/conso/bilan.py --version v4.1 [--version v4.0 …]
  python3 -I .claude/conso/bilan.py --depuis 2026-12-02T10:00 [--jusqu 2026-12-03T08:00]

--version vX.Y : du premier au dernier commit dont le message contient « (vX.Y) ».
Compte chaque réponse du modèle (sans doublon) de toutes les transcriptions du projet,
dans la période, et la range en :
  tête            sessions ouvertes par l'utilisateur, une ligne par session (titre)
  agents de tête  leurs sous-agents (par type)
  pile            sessions lancées par la pile (claude -p) et leurs sous-agents
Coût en dollars « équivalent API » (tarifs publics), pour comparer les postes entre eux ;
avec un abonnement, la référence réelle est le % de quota, tiré du relevé de la barre d'état.
"""
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[1]
DOSSIER = Path.home() / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(Path(__file__).resolve().parents[2]))  # transcriptions de ce projet
TRAVAUX = RACINE / ".claude/pile/travaux"
# $ par million de tokens : entrée, cache relu, cache écrit, sortie
TARIFS = {"opus": (5, 0.5, 6.25, 25), "sonnet": (3, 0.3, 3.75, 15), "haiku": (1, 0.1, 1.25, 5), "fable": (5, 0.5, 6.25, 25)}


def tarif(modele):
    for k, v in TARIFS.items():
        if k in modele:
            return v
    return TARIFS["sonnet"]


def cout(modele, u):
    e, cr, cw, s = tarif(modele)
    return (u["in"] * e + u["cr"] * cr + u["cw"] * cw + u["out"] * s) / 1e6


def sessions_pile():
    """session_id → nom de l'agent, pour les travaux de la pile."""
    res = {}
    if not TRAVAUX.is_dir():
        return res
    for d in TRAVAUX.iterdir():
        try:
            t = json.loads((d / "tache.json").read_text())
        except (OSError, ValueError):
            continue
        ids = list(t.get("sessions") or [])
        for f in d.glob("sortie*.log"):
            ids += re.findall(r'"session_id"\s*:\s*"([0-9a-f-]{36})"', f.read_text(errors="replace"))
        for s in ids:
            res[s] = t.get("agent") or t.get("type")
    return res


def date(ts):
    # horodatages des transcriptions : UTC (« …Z ») → heure locale naïve
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().replace(tzinfo=None)
    except (AttributeError, ValueError):
        return None


def periode_version(v):
    log = subprocess.run(["git", "log", "--format=%aI %s", f"--grep=({v})", "--fixed-strings"],
                         cwd=RACINE, capture_output=True, text=True).stdout.split("\n")
    commits = sorted((datetime.fromisoformat(l.split(" ")[0]).astimezone().replace(tzinfo=None), l.split(" ", 1)[1])
                     for l in log if l.strip())
    if not commits:
        sys.exit(f"Aucun commit « ({v}) ».")
    # Une retouche de documentation arrivée plus de 24 h après la fin de la version
    # (commit « docs(…) » tardif) n'allonge pas sa période.
    while len(commits) > 1 and commits[-1][1].startswith("docs(") \
            and (commits[-1][0] - commits[-2][0]).total_seconds() > 24 * 3600:
        commits.pop()
    return commits[0][0], commits[-1][0]


def titre_session(f):
    """Titre donné à la session (/rename, sinon titre automatique) et début de son identifiant."""
    titre = None
    try:
        with open(f, errors="replace") as fh:
            for l in fh:
                if '"custom-title"' in l or ('"ai-title"' in l and titre is None):
                    try:
                        e = json.loads(l)
                    except ValueError:
                        continue
                    if e.get("type") == "custom-title":
                        titre = "=" + (e.get("customTitle") or "")
                    elif e.get("type") == "ai-title" and not (titre or "").startswith("="):
                        titre = e.get("aiTitle")
    except OSError:
        pass
    titre = (titre or "sans titre").lstrip("=")[:30]
    return f"{titre} · {f.stem[:8]}"


def compter(debut, fin):
    pile = sessions_pile()
    postes = defaultdict(lambda: Counter())  # (catégorie, détail, modèle) → tokens
    vus = set()

    def lire(f, categorie, detail):
        try:
            fh = open(f, errors="replace")
        except OSError:
            return
        with fh:
            for l in fh:
                if '"usage"' not in l:
                    continue
                try:
                    e = json.loads(l)
                except ValueError:
                    continue
                m = e.get("message") or {}
                if e.get("type") != "assistant" or not isinstance(m, dict) or not m.get("usage"):
                    continue
                if m.get("id") in vus:
                    continue
                d = date(e.get("timestamp"))
                if d is None or not (debut <= d <= fin):
                    continue
                vus.add(m.get("id"))
                u = m["usage"]
                c = postes[(categorie, detail, m.get("model", "?"))]
                c["in"] += u.get("input_tokens") or 0
                c["cr"] += u.get("cache_read_input_tokens") or 0
                c["cw"] += u.get("cache_creation_input_tokens") or 0
                c["out"] += u.get("output_tokens") or 0
                c["appels"] += 1

    for f in DOSSIER.glob("*.jsonl"):
        if datetime.fromtimestamp(f.stat().st_mtime) < debut:
            continue
        sid = f.stem
        cat, det = ("pile", pile[sid]) if sid in pile else ("tête", titre_session(f))
        lire(f, cat, det)
        sous = DOSSIER / sid / "subagents"
        for sf in sous.glob("*.jsonl") if sous.is_dir() else []:
            try:
                typ = json.loads(sf.with_suffix(".meta.json").read_text()).get("agentType", "?")
            except (OSError, ValueError):
                typ = "?"
            lire(sf, "pile" if sid in pile else "agents de tête", typ if sid not in pile else f"{pile[sid]} → {typ}")
    return postes


def quota(debut, fin):
    """Points de % consommés sur la semaine et sur 5 h, d'après le relevé de la barre d'état.

    Plusieurs sessions écrivent dans le relevé : une session restée inactive y remet un
    pourcentage ancien, plus bas. On ne compte donc que les hausses du niveau le plus haut
    déjà vu dans la même fenêtre de quota, et une session qui répète
    son ancien pourcentage est ignorée. Nouvelle fenêtre : « resets_at » qui change
    (relevés récents), ou, à défaut, une chute de plus de 40 points."""
    f = ICI / "releve.jsonl"
    if not f.exists():
        return None
    lignes = []
    for l in f.read_text().splitlines():
        try:
            r = json.loads(l)
            lignes.append((datetime.fromisoformat(r["t"]), r))
        except (ValueError, KeyError):
            continue
    lignes.sort(key=lambda x: x[0])
    pts = {"h5": 0.0, "h7": 0.0}
    for k, kr in (("h5", "r5"), ("h7", "r7")):
        niveau = fenetre = None
        par_session = {}
        for t, r in lignes:
            v, rs = r.get(k), r.get(kr)
            if v is None:
                continue
            deja = par_session.get(r.get("session"))
            par_session[r.get("session")] = v
            if deja == v and niveau is not None and v < niveau:
                continue  # session inactive qui répète son ancien pourcentage
            if rs is not None and fenetre is not None and rs < fenetre:
                continue  # relevé d'une session en retard sur une fenêtre déjà finie
            nouvelle = (rs is not None and fenetre is not None and rs > fenetre + 60) or \
                       (niveau is not None and v < niveau - 40)
            if niveau is None:
                pass
            elif nouvelle:
                if debut <= t <= fin:
                    pts[k] += v
            elif v > niveau:
                if debut <= t <= fin:
                    pts[k] += v - niveau
            else:
                continue
            niveau = v
            if rs is not None:
                fenetre = rs
    return pts


def bilan(titre, debut, fin):
    postes = compter(debut, fin)
    total = sum(cout(m, u) for (_, _, m), u in postes.items()) or 1e-9
    print(f"## {titre}  ({debut:%d/%m %H:%M} → {fin:%d/%m %H:%M})")
    q = quota(debut, fin)
    if q and (q["h5"] or q["h7"]):
        print(f"Quota consommé : semaine +{q['h7']:.0f} points · fenêtres de 5 h, cumul +{q['h5']:.0f} points")
    else:
        print("Quota : pas encore de relevé sur cette période (la barre d'état le remplit).")
    par_cat = defaultdict(float)
    for (cat, _, m), u in postes.items():
        par_cat[cat] += cout(m, u)
    print(f"Équivalent API : {total:.2f} $ — " + " · ".join(f"{c} {100 * v / total:.0f} %" for c, v in sorted(par_cat.items(), key=lambda x: -x[1])))
    print("Plus gros postes :")
    lignes = sorted(((cout(m, u), cat, det, m, u) for (cat, det, m), u in postes.items()), key=lambda x: -x[0])
    for c, cat, det, m, u in lignes[:8]:
        print(f"  {c:7.2f} $ ({100 * c / total:3.0f} %)  {cat:14} {det:42} {m:18} {u['appels']:5} appels · "
              f"relu {u['cr'] / 1e6:.1f}M · sortie {u['out'] / 1e3:.0f}k")
    print()


def main():
    a = sys.argv[1:]
    if "--version" in a:
        for i, x in enumerate(a):
            if x == "--version":
                d, f = periode_version(a[i + 1])
                bilan(f"Version {a[i + 1]}", d, f)
    elif "--depuis" in a:
        d = datetime.fromisoformat(a[a.index("--depuis") + 1])
        f = datetime.fromisoformat(a[a.index("--jusqu") + 1]) if "--jusqu" in a else datetime.now()
        bilan("Période", d, f)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
