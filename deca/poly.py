#!/usr/bin/env python3
"""Cherche dans le polycopié du Projet GL page par page, sans relire le PDF à chaque fois.

  python3 -I .claude/deca/poly.py chercher MOT [MOT...]   pages où apparaissent tous les mots
  python3 -I .claude/deca/poly.py page N [M]              texte des pages N à M (numéros du PDF)
  python3 -I .claude/deca/poly.py chapitres               chapitres [Nom] et leur première page

Le texte est extrait une fois (pdftotext, une page par saut de page \\f) dans
<racine du projet>/build/poly/poly.txt (hors du dépôt .claude, qui est public : le texte
du poly ne doit jamais y être commité), puis réutilisé tant que le PDF ne change pas.
Recherche sans casse ni accents. PDF : $POLY_PDF, sinon le premier qui existe parmi
sources/polycopie/poly-projet-GL.pdf et global/doc/poly-projet-GL.pdf.
Les numéros sont ceux du PDF, ceux que citent \\poly{Chapitre}{NN} et les résumés.
"""
import os
import re
import subprocess
import sys
import unicodedata

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # …/.claude/deca/poly.py
CANDIDATS = [os.path.join(RACINE, c) for c in
             ("sources/polycopie/poly-projet-GL.pdf", "global/doc/poly-projet-GL.pdf")]
PDF = os.environ.get("POLY_PDF") or next((c for c in CANDIDATS if os.path.exists(c)), CANDIDATS[0])
CACHE = os.path.join(RACINE, "build", "poly", "poly.txt")  # chemin absolu, quel que soit le dossier courant


def pages():
    if not os.path.exists(PDF):
        sys.exit(f"polycopié introuvable : {PDF} (POLY_PDF=… pour un autre emplacement)")
    if not os.path.exists(CACHE) or os.path.getmtime(CACHE) < os.path.getmtime(PDF):
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        subprocess.run(["pdftotext", "-layout", PDF, CACHE], check=True)
    return open(CACHE, encoding="utf-8", errors="replace").read().split("\f")


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def chercher(mots):
    mots = [norm(m) for m in mots]
    trouve = 0
    for i, p in enumerate(pages(), 1):
        np_ = norm(p)
        if all(m in np_ for m in mots):
            trouve += 1
            lignes = [l.strip() for l in p.splitlines() if norm(mots[0]) in norm(l)]
            extrait = re.sub(r"\s+", " ", lignes[0])[:110] if lignes else ""
            print(f"p.{i:3d}  {extrait}")
    if not trouve:
        print("aucune page")


def page(n, m=None):
    ps = pages()
    for i in range(n, (m or n) + 1):
        if 1 <= i <= len(ps):
            print(f"===== page {i} =====")
            print("\n".join(l.rstrip() for l in ps[i - 1].splitlines() if l.strip()))


def chapitres():
    avant = None
    for i, p in enumerate(pages(), 1):
        lignes = p.splitlines()
        for k, l in enumerate(lignes[:6]):
            mm = re.match(r"\s*\[([A-Za-z-]+)\]", l)
            if mm and mm.group(1) != avant and i > 8:   # pages 1-8 : table des matières
                avant = mm.group(1)
                titre = next((t.strip() for t in lignes[k + 1:k + 4] if t.strip()), "")
                print(f"p.{i:3d}  [{avant}] {titre[:80]}")
            if mm:
                break


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
    elif a[0] == "chercher" and len(a) > 1:
        chercher(a[1:])
    elif a[0] == "page" and len(a) > 1:
        page(int(a[1]), int(a[2]) if len(a) > 2 else None)
    elif a[0] == "chapitres":
        chapitres()
    else:
        sys.exit(__doc__)
