#!/usr/bin/env python3
"""Hook PreToolUse (Bash) : règles du projet interface-perso appliquées par la machine.

  - git push : refusé dans la pile, refusé s'il est forcé ou s'il vise main. --force-with-lease sur une
    autre branche demande confirmation.
  - Commandes dangereuses pour PCD (données effacées, accès coupés, secrets, droits d'administrateur) :
    confirmation de Romain dans la session principale, refus dans la pile. Regardées seulement si la
    commande passe par ssh vers pcd, ou si la session tourne sur PCD.
Une commande cachée dans un script échappe au hook : il aide à tenir la règle, il ne la remplace pas.
Filet indépendant pour les push : hooks/git/pre-push.
"""
import json
import os
import re
import socket
import sys

DEBUT = r"(?:^|[;&|\n(`{]|\$\(|\b(?:eval|sudo|env|rtk|proxy|exec|time|then|do)\b)\s*(?:[A-Za-z_]\w*=\S*\s+)*"
PUSH = re.compile(DEBUT + r"git\b(?:\s+(?:-[Cc]\s+\S+|-\S+))*\s+push\b([^;&|\n]*)")
VERS_PCD = re.compile(r"\bssh(?:\.exe)?\b[^\n]*?\s(?:\w+@)?pcd(?=[\s'\";]|$)")
DANGERS_PCD = [
    (re.compile(r"\bcompose\b[^;&|\n]*\bdown\b[^;&|\n]*\s(?:-\w*v\w*|--volumes)\b"), "efface la base et les fichiers"),
    (re.compile(r"\bdocker\b[^;&|\n]*\bvolume\s+(?:rm|remove|prune)\b|\bdocker\s+system\s+prune\b"), "supprime des volumes Docker"),
    (re.compile(r"\bmanage\.py\s+(?:exemples|flush)\b"), "écrit ou efface des données de l'application"),
    (re.compile(r"\bacces\b[^;&|\n]*--(?:couper|rouvrir)\b"), "change les accès des appareils"),
    (re.compile(r"\bCLE_SECRETE\b|\bADRESSE\s*="), "touche à CLE_SECRETE ou ADRESSE"),
    (re.compile(r"\bpcd-claude-admin\s+(?:installation|\d+)"), "rend des droits d'administrateur"),
    (re.compile(r"\bpcd-donnees\s+(?:ouvrir|fermer)\b"), "ouvre ou ferme les données chiffrées"),
    (re.compile(r"\b(?:reboot|poweroff|shutdown|mkfs\S*|cryptsetup)\b"), "arrête la machine ou touche à ses disques"),
]


def decider(commande, pile=False, sur_pcd=False):
    """(décision, raison), ou None si la commande ne pose pas de problème."""
    nette = re.sub(r"[\"'\\]", " ", commande)
    for m in PUSH.finditer(nette):
        mots = m.group(1).split()
        if pile:
            return "deny", "Push refusé dans un travail de la pile : la session principale pousse."
        if any(x in ("--force", "--mirror") or re.fullmatch(r"-\w*f\w*", x) or x.startswith("+") for x in mots):
            return "deny", "Push forcé refusé (garde_interface)."
        if any(re.fullmatch(r"(?:\S*:)?(?:refs/heads/)?main", x) for x in mots):
            return "deny", "Push direct sur main refusé : passer par une pull request (skill livraison)."
        if any(x.startswith("--force-with-lease") for x in mots):
            return "ask", "Push qui réécrit une branche distante : confirmation de Romain."
    if sur_pcd or VERS_PCD.search(commande):
        for motif, effet in DANGERS_PCD:
            if motif.search(nette):
                raison = f"Sur PCD, cette commande {effet} : accord de Romain nécessaire (docs/pcd.md)."
                return ("deny" if pile else "ask"), raison
    return None


def main():
    try:
        entree = json.load(sys.stdin)
    except (ValueError, OSError):
        return
    if entree.get("tool_name") != "Bash":
        return
    commande = (entree.get("tool_input") or {}).get("command", "")
    res = decider(commande, bool(os.environ.get("PILE_TRAVAIL")), socket.gethostname().split(".")[0].lower() == "pcd")
    if res:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": res[0],
            "permissionDecisionReason": res[1]}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
