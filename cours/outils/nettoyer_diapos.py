#!/usr/bin/env python3
"""Extrait le texte d'un PDF de diapos en retirant le bruit (en-têtes/pieds répétés,
pages d'animation intermédiaires). Usage : nettoyer_diapos.py fichier.pdf > sortie.txt"""
import subprocess, sys, re
from collections import Counter

pdf = sys.argv[1]
brut = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
pages = [[re.sub(r"\s+", " ", l).strip() for l in p.splitlines()] for p in brut.split("\f")]
pages = [[l for l in p if l] for p in pages]
n = max(len(pages), 1)
freq = Counter(l for p in pages for l in set(p))
bruit = {l for l, c in freq.items() if c > 0.4 * n and n > 6}
propres = []
for i, p in enumerate(pages):
    p = [l for l in p if l not in bruit and not re.fullmatch(r"<?\s*\d+\s*/\s*\d+\s*>?", l)]
    if p:
        propres.append((i + 1, p))
sortie = []
for k, (num, p) in enumerate(propres):
    # page d'animation : contenu inclus dans la page suivante -> ignorée
    if k + 1 < len(propres) and set(p) <= set(propres[k + 1][1]):
        continue
    sortie.append(f"--- p.{num} ---\n" + "\n".join(p))
print("\n".join(sortie))
