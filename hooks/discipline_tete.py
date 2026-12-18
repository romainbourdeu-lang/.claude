#!/usr/bin/env python3
"""Hook PostToolUse : rappelle à la session principale (« la tête ») ce qu'elle délègue.

Ne bloque rien : ajoute seulement un avertissement au contexte (additionalContext) quand la
session principale fait elle-même un travail que CLAUDE.md réserve aux agents :
  - compiler du LaTeX en boucle (verifier_latex.py, latexmk, make d'un résumé) plus de 3 fois ;
  - lancer les tests du compilateur Deca plus de 2 fois (mvn test, test-deca.sh) ;
  - lire une transcription, une source, un journal .log ou le polycopié entier.
Silencieux dans les sous-agents (champ agent_id de l'entrée) et dans les travaux de la pile
(variable PILE_TRAVAIL). Compteurs par session dans un fichier du dossier temporaire.
"""
import json
import os
import re
import sys
import tempfile
from pathlib import Path

SEUILS = {"latex": 3, "tests": 2}
# Début de commande : début de ligne ou après ; & | ( , avec rtk et VAR=val éventuels.
DEBUT = r"(?:^|[;&|(]\s*)(?:rtk\s+)?(?:\w+=\S*\s+)*"
COMPILE = re.compile(DEBUT + r"(?:python3?\s+(?:-\S+\s+)*\S*verifier_latex\.py|latexmk\b|make\b(?!\s+-C\s+aide)(\s+-\S+)*\s+(all|verifier|\d\d-[\w-]+)\b)")
TESTS = re.compile(DEBUT + r"(?:\S*test-deca\.sh|mvn\b[^|;&]*\btest\b)")
LECTURE = re.compile(r"(^|/)(transcriptions|sources)/|\.log$|\.srt$")
LIT_SHELL = re.compile(r"(^|[;&|]\s*)(rtk\s+)?(cat|less|more|head|tail|sed\s+-n|awk|rtk\s+read)\s")
POLY_ENTIER = re.compile(r"pdftotext(?![^|;&]*\s-[fl]\s)[^|;&]*poly[^|;&]*\.pdf")

CONSEILS = {
    "latex": "Compilations LaTeX répétées dans la session principale : confie la boucle « compiler → "
             "corriger » à l'agent verif-latex (mécanique) ou au rédacteur, et ne garde que son rapport.",
    "tests": "Tests Deca relancés dans la session principale : passe par l'agent test-runner, qui ne rend "
             "que les échecs groupés par étape.",
    "lecture": "La session principale ne lit pas de transcription, de source, de .log ni le polycopié entier "
               "(CLAUDE.md) : rtk grep -n ciblé, python3 -I .claude/deca/poly.py chercher|page, ou un agent "
               "(summarizer, redacteur-resume, relecteur-fond).",
    "poly": "Polycopié converti en entier : utiliser python3 -I .claude/deca/poly.py chercher MOT puis "
            "page N (texte en cache, sortie courte).",
}


def etat_fichier(session):
    nom = re.sub(r"[^\w-]", "", session or "inconnue")[:80]
    return Path(tempfile.gettempdir()) / f"claude-discipline-{nom}.json"


def main():
    if os.environ.get("PILE_TRAVAIL"):
        return
    try:
        entree = json.load(sys.stdin)
    except (ValueError, OSError):
        return
    if entree.get("agent_id") or entree.get("agent_type"):
        return
    outil = entree.get("tool_name", "")
    params = entree.get("tool_input") or {}
    commande = params.get("command", "") if outil == "Bash" else ""
    chemin = params.get("file_path", "") if outil == "Read" else ""

    alertes = []
    fichier = etat_fichier(entree.get("session_id"))
    try:
        etat = json.loads(fichier.read_text())
    except (OSError, ValueError):
        etat = {}

    # Le texte entre guillemets (sed, grep, consigne de pile) ne lance rien.
    # Le contenu d'un heredoc (<<'EOF' … EOF) non plus.
    sans_heredoc = re.sub(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n.*?\n\s*\1\s*(?:\n|$)", "\n",
                          commande or "", flags=re.S)
    hors_guillemets = re.sub(r"'[^']*'|\"[^\"]*\"", "''", sans_heredoc)
    for cle, motif in (("latex", COMPILE), ("tests", TESTS)):
        if motif.search(hors_guillemets):
            etat[cle] = etat.get(cle, 0) + 1
            n = etat[cle]
            if n > SEUILS[cle] and (n - SEUILS[cle]) % 3 == 1:   # au premier dépassement, puis tous les 3
                alertes.append(f"[{n}e fois] " + CONSEILS[cle])
    if chemin and LECTURE.search(chemin) and not params.get("limit"):
        alertes.append(CONSEILS["lecture"] + f" (lu : {chemin})")
    elif sans_heredoc and LIT_SHELL.search(sans_heredoc) and any(LECTURE.search(m.strip("'\"")) for m in sans_heredoc.split()):
        alertes.append(CONSEILS["lecture"])
    if sans_heredoc and POLY_ENTIER.search(sans_heredoc):
        alertes.append(CONSEILS["poly"])

    try:
        fichier.write_text(json.dumps(etat))
    except OSError:
        pass
    if alertes:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": "Rappel (hook discipline_tete) : " + " ".join(alertes)}},
            ensure_ascii=False))


if __name__ == "__main__":
    main()
