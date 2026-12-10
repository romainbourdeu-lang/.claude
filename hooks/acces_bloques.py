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

Une mention entre guillemets précédée de près par une négation (« jamais lire
… », « interdit : … », « ni … ») est une consigne, pas un accès : elle est
ignorée. Cela évite une fenêtre à chaque consigne de la pile qui rappelle
l'interdit.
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


NEGATION = re.compile(r"\b(jamais|interdit\w*|ni|ne\s+\w+\s+pas|aucun\w*|never|do not|don't)\b",
                      re.IGNORECASE)
FENETRE = 60  # caractères regardés avant la mention


def entre_guillemets(texte, pos):
    """Vrai si la position est à l'intérieur d'une chaîne '…' ou "…" du shell."""
    q = None
    i = 0
    while i < pos:
        c = texte[i]
        if q is None:
            if c == "\\":
                i += 1
            elif c in "'\"":
                q = c
        elif c == q:
            q = None
        elif c == "\\" and q == '"':
            i += 1
        i += 1
    return q is not None


def acces(regle, texte):
    """Vrai si une mention du motif ressemble à un accès (et pas à un interdit rappelé)."""
    for m in regle.finditer(texte):
        avant = texte[max(0, m.start() - FENETRE):m.start()]
        if not (entre_guillemets(texte, m.start()) and NEGATION.search(avant)):
            return True
    return False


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
            if acces(m, t):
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
