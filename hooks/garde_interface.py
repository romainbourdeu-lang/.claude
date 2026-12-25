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


ECHAPPE = re.compile(r"\\(?:x([0-9a-fA-F]{1,2})|u([0-9a-fA-F]{1,4})|U([0-9a-fA-F]{1,8})|([0-7]{1,3})|c(.)|(.))", re.S)


def caractere(m):
    """Un échappement de $'…'."""
    if m[1] or m[2] or m[3]:
        return chr(min(int(m[1] or m[2] or m[3], 16), 0x10FFFF))
    if m[4]:
        return chr(int(m[4], 8) & 255)
    if m[5]:
        return chr(ord(m[5]) & 31)
    return {"n": "\n", "t": "\t", "r": "\r", "a": "\a", "b": "\b", "e": "\x1b", "E": "\x1b", "f": "\f", "v": "\v"}.get(m[6], m[6])


class Lecteur:
    """Découpe une commande comme le ferait le shell. Résultat dans res : une liste de mots par commande simple,
    substitutions, sous-shells et heredocs compris. ValueError si le texte ne se lit pas."""

    def __init__(self, texte):
        self.t, self.i, self.res, self.chaines = texte, 0, [], []

    def suite(self, texte):
        return self.t.startswith(texte, self.i)

    def jusqu_a(self, fin):
        """Texte brut jusqu'au caractère de fin, barres obliques inverses comprises."""
        debut = self.i
        while self.i < len(self.t):
            if self.t[self.i] == fin:
                self.i += 1
                return self.t[debut:self.i - 1]
            self.i += 2 if self.t[self.i] == "\\" else 1
        raise ValueError(fin)

    def substitution(self):
        """$(…) ou `…` à la position courante : lit les commandes et rend un mot de remplacement."""
        if self.suite("$("):
            self.i += 2
            self.commandes(")")
        else:
            self.i += 1
            self.res += lire(re.sub(r"\\([`$\\])", r"\1", self.jusqu_a("`")))
        return "$()"

    def accolade(self, guillemets):
        """${…} : lu en entier, car « # », « << » ou une espace n'y ont pas leur sens habituel."""
        self.i += 2
        mot = "${"
        while self.i < len(self.t):
            c = self.t[self.i]
            if c == "}":
                self.i += 1
                return mot + c
            if self.suite("${"):
                mot += self.accolade(guillemets)
            elif self.suite("$(") or c == "`":
                mot += self.substitution()
            elif c == '"':
                self.i += 1
                mot += self.double('"')
            elif c == "'" and not guillemets:
                self.i += 1
                fin = self.t.index("'", self.i)
                mot += self.t[self.i:fin]
                self.i = fin + 1
            else:
                pas = 2 if c == "\\" else 1
                mot += self.t[self.i:self.i + pas]
                self.i += pas
        raise ValueError("}")

    def double(self, fin):
        """Contenu de guillemets doubles (fin = '"') ou d'un heredoc (fin = None)."""
        mot = ""
        while self.i < len(self.t):
            c = self.t[self.i]
            if c == fin:
                self.i += 1
                return mot
            if self.suite("$(") or c == "`":
                mot += self.substitution()
            elif self.suite("${"):
                mot += self.accolade(True)
            elif c == "\\":
                suivant = self.t[self.i + 1:self.i + 2]
                mot += "" if suivant == "\n" else suivant if suivant in '"\\$`' else c + suivant
                self.i += 2
            else:
                mot += c
                self.i += 1
        if fin:
            raise ValueError(fin)
        return mot

    def heredocs(self, docs, lus):
        for fin, tirets, brut in docs:
            corps = []
            while self.i < len(self.t):
                ligne, _, _ = self.t[self.i:].partition("\n")
                self.i += len(ligne) + 1
                if (ligne.lstrip("\t") if tirets else ligne) == fin:
                    break
                corps.append(ligne)
            else:
                raise ValueError(fin)
            corps = "\n".join(corps)
            if lus:
                self.res += lire(corps)
            if not brut:
                interieur = Lecteur(corps)
                interieur.double(None)
                self.res += interieur.res

    def commandes(self, fin=None):
        mots, mot, saute, docs, debut, tube = [], None, "", [], len(self.res), False

        def clore(commande=True):
            nonlocal mots, mot, saute
            if mot is not None and not saute:
                mots.append(mot)
                if fin and mot == "case":
                    raise ValueError(mot)  # « motif) » fermerait la substitution à tort
            if mot is not None:
                if saute == "<<<":
                    self.chaines.append(mot)
                saute = ""  # le mot qui suit une redirection est un nom de fichier
            mot = None
            if commande:
                if mots:
                    self.res.append(mots)
                mots, saute = [], ""

        while self.i < len(self.t):
            c = self.t[self.i]
            if c == fin:
                self.i += 1
                clore()
                return
            if self.suite("\\\n"):
                self.i += 2
            elif c == "\n":
                clore()
                self.i += 1
                if docs:
                    ligne = [m for x in self.res[debut:] for m in x]
                    self.heredocs(docs, tube or any(INTERPRETE.fullmatch(os.path.basename(m)) for m in ligne))
                    docs = []
                debut = len(self.res)
            elif c in " \t\r":
                clore(False)
                self.i += 1
            elif c == "#" and mot is None:
                self.i = (self.t + "\n").index("\n", self.i)
            elif self.suite("<(") or self.suite(">("):
                self.i += 2
                self.commandes(")")
                mot = (mot or "") + "$()"
            elif c in "<>" or self.suite("&>"):
                if mot is not None and mot.isdigit():
                    mot = None
                clore(False)
                m = re.compile(r"""<<(-?)(?!<)[ \t]*((?:'[^']*'|"[^"]*"|\\.|[^\s;&|()<>'"\\])+)""").match(self.t, self.i)
                if m:
                    docs.append((re.sub(r"""['"\\]""", "", m[2]), bool(m[1]), bool(re.search(r"""['"\\]""", m[2]))))
                    self.i = m.end()
                else:
                    saute = re.compile(r"&>>?|<<<|<[>&]?|>[>&|]?").match(self.t, self.i)[0]
                    self.i += len(saute)
            elif c in ";&|()":
                clore()
                self.i += 1
                tube = c == "|"
                if c == "(":
                    self.commandes(")")
            else:
                tube = False
                mot = mot or ""
                if self.suite("$(") or c == "`":
                    mot += self.substitution()
                elif self.suite("${"):
                    mot += self.accolade(False)
                elif self.suite("$["):
                    raise ValueError("$[")
                elif c == "'" or self.suite("$'"):
                    self.i += 1 if c == "'" else 2
                    if c == "'":
                        mot += self.t[self.i:self.t.index("'", self.i)]
                        self.i = self.t.index("'", self.i) + 1
                    else:
                        mot += ECHAPPE.sub(caractere, self.jusqu_a("'"))
                elif c == '"':
                    self.i += 1
                    mot += self.double('"')
                elif c == "\\":
                    mot += self.t[self.i + 1:self.i + 2]
                    self.i += 2
                else:
                    mot += c
                    self.i += 1
        if fin:
            raise ValueError(fin)
        clore()


def lire(texte):
    """Toutes les commandes simples d'un texte, y compris celles données à « bash -c », ssh ou eval."""
    lecteur = Lecteur(texte)
    lecteur.commandes()
    res = lecteur.res
    if any(INTERPRETE.fullmatch(os.path.basename(m)) for mots in res for m in mots):
        for x in lecteur.chaines:
            res += lire(x)
    for mots in list(res):
        for i, mot in enumerate(mots):
            if INTERPRETE.fullmatch(os.path.basename(mot)):
                for x in [" ".join(mots[i + 1:])] if mot == "eval" else mots[i + 1:]:
                    if re.search(r"\s", x):
                        res += lire(x)
                break
    return res


def contourne(mots):
    """La commande désactive-t-elle le pre-push (variables de la session, core.hooksPath) ?"""
    if any(re.match(r"(?:-\w*u|--un\w*=)?(?:CLAUDECODE|PILE_TRAVAIL|GIT_CONFIG\w*)(?:=|$)", x) for x in mots):
        return True
    noms = [os.path.basename(x) for x in mots]
    if "env" in noms and any(re.fullmatch(r"-|-\w*i\w*|--ig.*", x) for x in mots[noms.index("env") + 1:]):
        return True
    lecture = "config" in mots and "--get" in mots and "push" not in mots
    return not lecture and any(re.match(r"(?:--[\w-]+=)?core\.hookspath\b", x, re.I) for x in mots)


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
        if any(x.startswith("--no-veri") for x in args):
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
    jointe = re.sub(r"\\\r?\n", "", commande)
    try:
        liste = lire(commande)
        pushs = [mots for mots in liste if "push" in mots and any(os.path.basename(x) in ("git", "git.exe") for x in mots)]
        if any(contourne(mots) and (pushs or "config" in mots) for mots in liste):
            return "deny", "Commande qui désactive le hook pre-push : refusée."
        avis = [a for a in (decider_push(mots, pile) for mots in liste) if a]
        if avis:
            return next((a for a in avis if a[0] == "deny"), avis[0])
    except (ValueError, RecursionError):
        if "push" in re.sub(r"[\"'\\]", "", jointe):
            return ("deny" if pile else "ask"), "Commande avec un push que la garde ne sait pas lire : la simplifier."
    nette = re.sub(r"[\"'\\]", " ", jointe)
    if sur_pcd or VERS_PCD.search(jointe):
        for motif, effet in DANGERS_PCD:
            if motif.search(nette):
                raison = f"Sur PCD, cette commande {effet} : accord de Romain nécessaire (docs/pcd.md)."
                return ("deny" if pile else "ask"), raison
    return None


def est_pcd():
    return socket.gethostname().split(".")[0].lower() == "pcd"


def main():
    try:
        entree = json.load(sys.stdin)
    except (ValueError, OSError):
        return
    if entree.get("tool_name") != "Bash":
        return
    commande = (entree.get("tool_input") or {}).get("command", "")
    res = decider(commande, bool(os.environ.get("PILE_TRAVAIL")), est_pcd())
    if res:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": res[0],
            "permissionDecisionReason": res[1]}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
