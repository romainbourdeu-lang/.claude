#!/usr/bin/env python3
"""ow — confie une tâche à un worker OpenCode gratuit, avec cascade de secours.

Usage :
  ow [--rw] [--role capable|rapide] [--model NOM] [--timeout S] [-f FICHIER]... "consigne"

  --rw        agent qui peut modifier le dépôt (par défaut : lecture seule)
  --role      famille de modèles essayée d'abord (défaut : capable)
  --model     modèle essayé en premier (nom court de models.json)
  --timeout   délai maximal par essai, en secondes (défaut : 300 ; 900 en --rw)
  -f          fichier joint au message (répétable)
  --essais N  nombre maximal de modèles essayés (défaut : 4)

Sortie : une ligne d'en-tête « [ow] … », puis la réponse finale du worker.
En --rw, la liste des fichiers modifiés (d'après git) est ajoutée à la fin :
le superviseur doit relire le diff avant d'accepter.
Un seul worker --rw à la fois (verrou) ; les lectures peuvent tourner en parallèle.
Journal : .claude/opencode-tools/logs/ow.jsonl
"""
import argparse
import fcntl
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOGS = HERE / "logs"
MODELS = {k: v for k, v in json.loads((HERE / "models.json").read_text())["models"].items()
          if not v.get("desactive")}

# Secrets toujours refusés, plus les motifs de .claude/fichiers-interdits.txt (données du projet).
INTERDITS = [".env", "id_rsa", "id_ed25519", "id_ecdsa", ".pem", "/.ssh/", "oauth-token", ".gemini/",
             "/.config/gemini", "credentials", ".netrc", ".npmrc", ".pypirc", "/.aws/", "api_key"]
_liste = Path(__file__).resolve().parents[1] / "fichiers-interdits.txt"
if _liste.exists():
    INTERDITS += [l.strip() for l in _liste.read_text().splitlines() if l.strip() and not l.startswith("#")]

ERREURS_PASSAGERES = re.compile(
    r"rate.?limit|quota|429|too many requests|overloaded|unavailable|5\d\d|timeout|ECONNRESET|"
    r"model.*not.*(found|available)|provider.*error",
    re.I,
)


def ordre(role, premier):
    noms = list(MODELS)
    meme = [n for n in noms if MODELS[n]["role"] == role]
    autres = [n for n in noms if MODELS[n]["role"] != role]
    seq = meme + autres
    if premier:
        if premier not in MODELS:
            sys.exit(f"[ow] modèle inconnu : {premier} (choix : {', '.join(noms)})")
        seq = [premier] + [n for n in seq if n != premier]
    return seq


def git_modifies():
    """Fichiers modifiés ou nouveaux selon git, avec leur date et taille :
    un fichier déjà modifié avant le worker puis retouché est aussi détecté."""
    out = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all"],
        cwd=ROOT, capture_output=True, text=True,
    ).stdout
    etat = {}
    for l in out.splitlines():
        chemin = l[3:].split(" -> ")[-1].strip('"')
        try:
            st = (ROOT / chemin).stat()
            etat[chemin] = (st.st_mtime_ns, st.st_size)
        except OSError:
            etat[chemin] = None
    return etat


def option_archived():
    """« --archived » (session rangée d'office) n'existe pas dans toutes les versions d'opencode."""
    aide = subprocess.run(["opencode", "run", "--help"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return ["--archived"] if "--archived" in aide.stdout + aide.stderr else []


def essai(agent, consigne, fichiers, delai):
    cmd = ["opencode", "run", "--agent", agent, "--format", "json", *option_archived(), "--title", "ow"]
    for f in fichiers:
        cmd += ["--file", f]
    cmd.append(consigne)
    debut = time.time()
    p = subprocess.Popen(
        cmd, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True, start_new_session=True,
    )
    try:
        out, err = p.communicate(timeout=delai)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGTERM)
        try:
            p.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            p.communicate()
        return None, f"délai dépassé ({delai} s)", time.time() - debut
    textes, erreurs, dernier_msg = [], [], None
    for ligne in out.splitlines():
        try:
            e = json.loads(ligne)
        except ValueError:
            continue
        part = e.get("part") or {}
        if e.get("type") == "text" and part.get("text"):
            # On ne garde que le texte du dernier message (la réponse finale).
            if part.get("messageID") != dernier_msg:
                textes, dernier_msg = [], part.get("messageID")
            textes.append(part["text"])
        elif e.get("type") == "error" or "error" in e:
            erreurs.append(json.dumps(e.get("error", e), ensure_ascii=False)[:300])
    duree = time.time() - debut
    texte = "\n".join(textes).strip()
    if p.returncode != 0 or (not texte and erreurs) or not texte:
        motif = "; ".join(erreurs) or err.strip()[-300:] or f"code {p.returncode}, aucune réponse"
        return None, motif, duree
    return texte, None, duree


def journal(entree):
    LOGS.mkdir(exist_ok=True)
    with open(LOGS / "ow.jsonl", "a") as f:
        f.write(json.dumps(entree, ensure_ascii=False) + "\n")


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("--rw", action="store_true")
    ap.add_argument("--role", choices=["capable", "rapide"], default="capable")
    ap.add_argument("--model")
    ap.add_argument("--timeout", type=int)
    ap.add_argument("--essais", type=int, default=4)
    ap.add_argument("-f", "--file", action="append", default=[])
    ap.add_argument("consigne", nargs="+")
    a = ap.parse_args()
    for f in a.file:
        chemin = str(Path(f).resolve())
        if any(x in chemin for x in INTERDITS):
            sys.exit(f"[ow] refusé : {f} ressemble à un secret ou à une donnée protégée (.claude/fichiers-interdits.txt)")
    consigne = " ".join(a.consigne)
    delai = a.timeout or (900 if a.rw else 300)
    prefixe = "rw" if a.rw else "ro"

    verrou = None
    if a.rw:
        LOGS.mkdir(exist_ok=True)
        verrou = open(LOGS / "rw.lock", "w")
        fcntl.flock(verrou, fcntl.LOCK_EX)  # attend la fin d'un autre worker --rw
        avant = git_modifies()

    echecs = []
    for nom in ordre(a.role, a.model)[: a.essais]:
        agent = f"{prefixe}-{nom}"
        texte, motif, duree = essai(agent, consigne, a.file, delai)
        journal({"t": int(time.time()), "agent": agent, "ok": texte is not None,
                 "duree": round(duree, 1), "motif": motif, "rw": a.rw})
        if texte is not None:
            print(f"[ow] agent={agent} durée={duree:.0f}s échecs={len(echecs)}")
            print(texte)
            if a.rw:
                apres = git_modifies()
                modifies = sorted(k for k in apres if apres[k] != avant.get(k, "absent")) or ["(aucun fichier modifié selon git status)"]
                print("\n[ow] fichiers touchés (relire le diff) : " + ", ".join(modifies))
            return 0
        echecs.append(f"{agent}: {motif}")
        if a.rw and git_modifies() != avant:
            # Un worker a modifié des fichiers puis a échoué : ne pas empiler un second essai.
            print("[ow] ÉCHEC après modification partielle — relire et annuler si besoin :")
            print("\n".join(echecs))
            return 2
    print("[ow] ÉCHEC de tous les essais :")
    print("\n".join(echecs))
    return 1


if __name__ == "__main__":
    sys.exit(main())
