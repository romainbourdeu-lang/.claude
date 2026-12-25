#!/usr/bin/env python3
"""Hook PreToolUse (Bash) : règles du projet interface-perso appliquées par la machine.

  - git push : refusé dans la pile, refusé s'il réécrit une branche, vise main ou contourne le pre-push.
    Supprimer une branche distante demande confirmation. Réécrire une branche : Romain, dans un terminal.
  - Commandes dangereuses pour PCD (données effacées, accès coupés, secrets, droits d'administrateur) :
    confirmation de Romain dans la session principale, refus dans la pile. Regardées seulement si la
    commande passe par ssh vers pcd, ou si la session tourne sur PCD.
Une commande cachée dans un script échappe au hook : il aide à tenir la règle, il ne la remplace pas.
Filet indépendant pour les push : hooks/git/pre-push, qui voit les vraies branches (HEAD, alias, variables).
pile.py applique aussi decider() aux commandes ajoutées avec --cmd.
"""
import json
import os
import re
import socket
import sys

# Un mot du shell (guillemets compris), un commentaire ou un séparateur de commandes.
JETON = re.compile(r"""[ \t\r]+|(?P<commentaire>\#[^\n]*)|(?P<separateur>[;&|()<>`\n]+)
    |(?P<mot>(?:[^\s;&|()<>`'"\\]|\\.|'[^']*'|"(?:[^"\\]|\\.)*")+)""", re.X | re.S)
MORCEAU = re.compile(r"""'([^']*)'|"((?:[^"\\]|\\.)*)"|\\(.)|([^'"\\]+)""", re.S)
HEREDOC = re.compile(r"""^([^\n]*?)(?<!<)<<(?!<)-?[ \t]*(['"]?)(\w+)\2([^\n]*)\n(.*?)^[ \t]*\3[ \t]*$""", re.M | re.S)
INTERPRETE = re.compile(r"(?:ba|z|da|k)?sh|ssh(?:\.exe)?|eval|xargs|su|watch|parallel")
AVEC_VALEUR = ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env", "--super-prefix")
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


def sans_heredoc(texte):
    """Retire le contenu des heredocs, sauf s'il est donné à un interpréteur."""
    def garder(m):
        ligne = m[1] + " " + m[4]
        lu = any(INTERPRETE.fullmatch(os.path.basename(x)) for x in re.split(r"[\s|;&()]+", ligne))
        return ligne + ("\n" + m[5] if lu else "")
    return HEREDOC.sub(garder, texte)


def commandes(texte):
    """Liste des commandes simples (listes de mots sans guillemets), sous-commandes comprises.
    ValueError si le texte ne se lit pas comme du shell."""
    texte = sans_heredoc(texte)
    res, mots, pos = [], [], 0
    imbriques = []
    while pos < len(texte):
        m = JETON.match(texte, pos)
        if not m:
            raise ValueError(texte[pos:pos + 20])
        pos = m.end()
        if m["separateur"]:
            res.append(mots)
            mots = []
        elif m["mot"]:
            mots.append("".join(next((g for g in x if g), "") for x in MORCEAU.findall(m["mot"])))
            # "$(…)" et "`…`" s'exécutent même entre guillemets doubles.
            imbriques += [a or b for d in re.findall(r'"((?:[^"\\]|\\.)*)"', m["mot"], re.S)
                          for a, b in re.findall(r"\$\((.*)\)|`([^`]*)`", d, re.S)]
    res.append(mots)
    for mots in list(res):
        for i, mot in enumerate(mots):
            if INTERPRETE.fullmatch(os.path.basename(mot)):
                imbriques += [x for x in mots[i + 1:] if re.search(r"\s", x)]
                if mot == "eval":
                    imbriques.append(" ".join(mots[i + 1:]))
                break
    for x in imbriques:
        res += commandes(x)
    return [c for c in res if c]


def decider_push(mots, pile):
    """Décision pour une commande simple, ou None."""
    for i, mot in enumerate(mots):
        if os.path.basename(mot) not in ("git", "git.exe"):
            continue
        k = i + 1
        while k < len(mots) and mots[k].startswith("-"):
            k += 2 if mots[k] in AVEC_VALEUR else 1
        if k >= len(mots) or mots[k] != "push":
            continue
        if pile:
            return "deny", "Push refusé dans un travail de la pile : la session principale pousse."
        args = mots[k + 1:]
        if (any("hookspath" in x.lower() or re.match(r"(?:CLAUDECODE|PILE_TRAVAIL|GIT_CONFIG\w*)(?:=|$)", x) for x in mots[:k])
                or any(x.startswith("--no-veri") for x in args)):
            return "deny", "Push qui contourne le hook pre-push : refusé."
        # Git accepte les options abrégées : --forc, --mir, --al…
        if any(re.match(r"--(?:fo(?!l)|mi|pru)|\+", x) or re.fullmatch(r"-[a-zA-Z]*f[a-zA-Z]*", x) for x in args):
            return "deny", "Push qui réécrit une branche distante : refusé. Fusionner main dans la branche, ou laisser Romain le faire."
        if any(re.match(r"--(?:al|br)", x) or re.fullmatch(r"(?:\S*:)?(?:(?:refs/)?heads/)?main", x) for x in args):
            return "deny", "Push direct sur main refusé : passer par une pull request (skill livraison)."
        if any(re.match(r"--de|:.", x) or re.fullmatch(r"-[a-zA-Z]*d[a-zA-Z]*", x) for x in args):
            return "ask", "Suppression d'une branche distante : confirmation de Romain."
    return None


def decider(commande, pile=False, sur_pcd=False):
    """(décision, raison), ou None si la commande ne pose pas de problème."""
    commande = re.sub(r"\\\r?\n", "", commande)
    try:
        avis = [a for a in (decider_push(mots, pile) for mots in commandes(commande)) if a]
        if avis:
            return next((a for a in avis if a[0] == "deny"), avis[0])
    except (ValueError, RecursionError):
        if re.search(r"\bgit\b[^\n]*\bpush\b", commande):
            return ("deny" if pile else "ask"), "Commande avec un push que la garde ne sait pas lire : la simplifier."
    nette = re.sub(r"[\"'\\]", " ", commande)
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
