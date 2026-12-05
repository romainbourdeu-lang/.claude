#!/usr/bin/env python3
"""Hook PreToolUse : protège les données personnelles de l'utilisateur.

Les motifs (expressions régulières, sans tenir compte de la casse) sont lus dans
.claude/acces-bloques.txt, une ligne par motif, « # » pour les commentaires.
Si une commande Bash, ou un chemin donné à Read, Grep, Glob, Edit, Write ou
NotebookEdit, correspond à l'un d'eux :
  - dans la session principale : Claude Code demande la confirmation de
    l'utilisateur, qui seul peut accepter ;
  - dans un travail de la pile (variable PILE_TRAVAIL) : l'accès est refusé.
Sans fichier de motifs, rien n'est bloqué.
"""
import json
import os
import re
import sys
from pathlib import Path

MOTIFS = Path(__file__).resolve().parents[1] / "acces-bloques.txt"


def motifs():
    try:
        lignes = MOTIFS.read_text().splitlines()
    except OSError:
        return []
    res = []
    for l in lignes:
        l = l.strip()
        if l and not l.startswith("#"):
            try:
                res.append(re.compile(l, re.IGNORECASE | re.DOTALL))
            except re.error:
                pass
    return res


def textes(outil, entree):
    """Ce qui désigne un fichier ou une commande (pas le contenu écrit ni la description)."""
    cles = ["command", "file_path", "path", "notebook_path"]
    if outil == "Glob":
        cles.append("pattern")
    return [entree[k] for k in cles if isinstance(entree.get(k), str)]


def main():
    try:
        e = json.load(sys.stdin)
    except ValueError:
        return
    regles = motifs()
    if not regles:
        return
    outil = e.get("tool_name", "")
    for t in textes(outil, e.get("tool_input") or {}):
        for m in regles:
            if m.search(t):
                pile = os.environ.get("PILE_TRAVAIL") or os.environ.get("CONVIA_PILE")
                raison = (f"Accès protégé (motif « {m.pattern} » de .claude/acces-bloques.txt) : "
                          "données personnelles de l'utilisateur. ")
                if pile:
                    decision = "deny"
                    raison += "Interdit dans un travail de la pile : signale le besoin dans ton rapport."
                else:
                    decision = "ask"
                    raison += ("L'utilisateur doit avoir donné son accord dans la conversation, après qu'on "
                               "lui a dit précisément ce qui serait lu. Sinon, refuser.")
                print(json.dumps({"hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": decision,
                    "permissionDecisionReason": raison}}, ensure_ascii=False))
                return


if __name__ == "__main__":
    main()
