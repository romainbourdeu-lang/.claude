#!/usr/bin/env python3
"""Hook PreToolUse : la session principale ne lit pas un gros fichier de code en entier.

Chaque lecture reste dans le contexte de la tête, qui le relit à chaque action et
se compacte plus vite. Au-delà de LIGNES_MAX lignes, il faut lire un passage
ciblé (Read avec offset et limit, sed -n A,Bp, grep -n) ou demander une carte à
l'agent code-explorer.

Refusé dans la session principale seulement : lecture d'un fichier de code de
plus de LIGNES_MAX lignes sans limite (Read, cat), ou d'un passage de plus de
LIGNES_MAX lignes (sed -n A,Bp, head -n N). Les agents (champ agent_id) et les
travaux de la pile (variable PILE_TRAVAIL) ne sont pas concernés.
"""
import json
import os
import re
import shlex
import sys
from pathlib import Path

LIGNES_MAX = 200
CODE = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".rs", ".css", ".py", ".sh", ".sql", ".html", ".vue"}
SEPARATEURS = {";", "&&", "||", "|", "&", "\n", "(", ")"}


def lignes(chemin, cwd):
    p = Path(chemin)
    if not p.is_absolute():
        p = Path(cwd) / p
    if p.suffix.lower() not in CODE or not p.is_file():
        return 0
    try:
        with open(p, "rb") as f:
            return sum(1 for _ in f)
    except OSError:
        return 0


def verifier_bash(commande, cwd):
    try:
        lex = shlex.shlex(commande, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        jetons = list(lex)
    except ValueError:
        return None
    i = 0
    while i < len(jetons):
        j = jetons[i]
        debut = i == 0 or jetons[i - 1] in SEPARATEURS or jetons[i - 1] == "rtk"
        if debut and j == "cat":
            k = i + 1
            while k < len(jetons) and jetons[k] not in SEPARATEURS and not jetons[k].startswith((">", "<")):
                n = lignes(jetons[k], cwd)
                if n > LIGNES_MAX:
                    return f"« cat {jetons[k]} » affiche {n} lignes"
                k += 1
        elif debut and j == "sed":
            for t in jetons[i + 1:i + 4]:
                m = re.fullmatch(r"(\d+),(\d+)p", t)
                if m and int(m.group(2)) - int(m.group(1)) > LIGNES_MAX:
                    return f"« sed -n {t} » affiche {int(m.group(2)) - int(m.group(1)) + 1} lignes"
        elif debut and j == "head":
            for a, b in zip(jetons[i + 1:i + 4], jetons[i + 2:i + 5] + [""]):
                n = b if a == "-n" else a[1:] if re.fullmatch(r"-\d+", a) else a[2:] if re.fullmatch(r"-n\d+", a) else None
                if n and n.isdigit() and int(n) > LIGNES_MAX:
                    return f"« head » de {n} lignes"
        i += 1
    return None


def main():
    if os.environ.get("PILE_TRAVAIL") or os.environ.get("CONVIA_PILE"):
        return
    try:
        e = json.load(sys.stdin)
    except ValueError:
        return
    if e.get("agent_id") or e.get("agent_type"):
        return
    entree = e.get("tool_input") or {}
    cwd = e.get("cwd") or os.getcwd()
    motif = None
    if e.get("tool_name") == "Read" and isinstance(entree.get("file_path"), str):
        n = lignes(entree["file_path"], cwd)
        limite = entree.get("limit")
        if n > LIGNES_MAX and (not isinstance(limite, int) or limite > LIGNES_MAX):
            motif = f"{entree['file_path']} fait {n} lignes"
    elif e.get("tool_name") == "Bash" and isinstance(entree.get("command"), str):
        motif = verifier_bash(entree["command"], cwd)
    if motif:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": (
                f"Lecture trop longue pour la session principale ({motif}, plus de {LIGNES_MAX}). "
                "Lis un passage ciblé (grep -n pour trouver l'endroit, puis Read avec offset et limit "
                f"≤ {LIGNES_MAX}, ou sed -n A,Bp), ou demande une carte à l'agent code-explorer.")}},
            ensure_ascii=False))


if __name__ == "__main__":
    main()
