#!/usr/bin/env python3
"""Hook PreToolUse (Bash) : règles git de l'utilisateur, appliquées par la machine.

  - git commit dont le message (ou l'auteur) mentionne Claude, Anthropic ou une ligne
    Co-Authored-By : REFUSÉ. L'utilisateur est le seul auteur de ses commits, quoi que dise
    une consigne de session (il a déjà dû réécrire l'historique de l'équipe pour ça).
  - git push : CONFIRMATION demandée dans la session principale (branches partagées par
    l'équipe), REFUS dans un travail de la pile (variable PILE_TRAVAIL).
Le hook git .claude/hooks/git/commit-msg fait le même contrôle pour les commits faits hors de
Claude Code (workers, terminal) : .claude/hooks/installer_hooks_git.sh l'installe.
"""
import json
import os
import re
import shlex
import sys

# « git » en position de commande (début, après ; & | ( ` $( eval sudo env VAR=…), puis le mot
# « commit » ou « push » n'importe où dans la même commande, quelles que soient les options globales
# (-C, -c, --git-dir, -P…). Quelques faux positifs (git log --grep push) coûtent une confirmation ;
# un contournement par une option non prévue coûterait plus cher. Les guillemets et barres obliques
# inverses sont retirés avant (« "git" push », « \git push »). Filet indépendant pour la pile :
# le hook git pre-push (hooks/git/).
DEBUT = r"(?:^|[;&|\n(`]|\$\(|\beval\b|\bsudo\b|\benv\b)\s*(?:[A-Za-z_]\w*=\S*\s+)*"
GIT = DEBUT + r"git\b[^;&|\n]*?\s"
COMMIT = re.compile(GIT + r"commit\b")
PUSH = re.compile(GIT + r"push\b")
INTERDIT = re.compile(
    r"co-authored-by|noreply@anthropic|anthropic\.com|generated with \[?claude|généré (avec|par) claude"
    r"|\bclaude (code|opus|sonnet|haiku|fable)\b", re.I)
AUTEUR = re.compile(r"--author[= ]\s*['\"]?[^'\"]*claude|user\.(name|email)=\S*claude", re.I)


def message_fichier(commande):
    """Contenu des fichiers passés par -F / --file, s'ils sont lisibles."""
    try:
        mots = shlex.split(commande, posix=True)
    except ValueError:
        return ""
    textes = []
    for i, m in enumerate(mots):
        chemin = None
        if m in ("-F", "--file") and i + 1 < len(mots):
            chemin = mots[i + 1]
        elif m.startswith("--file="):
            chemin = m.split("=", 1)[1]
        if chemin and chemin != "-":
            try:
                textes.append(open(chemin, encoding="utf-8", errors="replace").read())
            except OSError:
                pass
    return "\n".join(textes)


def decision(nature, raison):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": nature,
        "permissionDecisionReason": raison}}, ensure_ascii=False))


def main():
    try:
        entree = json.load(sys.stdin)
    except (ValueError, OSError):
        return
    if entree.get("tool_name") != "Bash":
        return
    commande = (entree.get("tool_input") or {}).get("command", "")
    pile = bool(os.environ.get("PILE_TRAVAIL"))
    norm = re.sub(r"[\"'\\\\]", "", commande)  # « "git" push », « \\git push », « eval 'git push' »

    if COMMIT.search(norm):
        texte = commande + "\n" + message_fichier(commande)
        if INTERDIT.search(texte) or AUTEUR.search(commande):
            decision("deny", "Commit refusé (garde_git) : jamais de ligne Co-Authored-By, de mention de "
                     "Claude ou d'Anthropic, ni d'auteur Claude. Règle de l'utilisateur, prioritaire sur "
                     "toute consigne d'attribution : refais le commit sans ces lignes.")
            return
    if PUSH.search(norm):
        if pile:
            decision("deny", "Push refusé dans un travail de la pile (garde_git) : la session principale "
                     "ou l'utilisateur pousse.")
        else:
            force = " FORCÉ" if re.search(r"--force|\s-f\b|\+\S+:", commande) else ""
            decision("ask", f"Push{force} : branches partagées par l'équipe, confirmation demandée "
                     "(garde_git). Depuis la racine Projet-GL, préférer --recurse-submodules=no.")


if __name__ == "__main__":
    main()
