#!/usr/bin/env python3
"""Convertit les pages HTML archivées du site archivé (un thème Hugo « gdoc » est reconnu) en Markdown.
Usage : outils/.venv/bin/python -I outils/site_vers_markdown.py <dossier_html> <dossier_md>"""
import os, re, sys
from markdownify import markdownify

src, dst = sys.argv[1], sys.argv[2]
for racine, _, fichiers in os.walk(src):
    for f in fichiers:
        if not f.endswith(".html"):
            continue
        html = open(os.path.join(racine, f), encoding="utf-8").read()
        m = re.search(r'<div class="gdoc-page__content[^>]*>(.*?)</article>', html, re.S) \
            or re.search(r"<article[^>]*>(.*?)</article>", html, re.S) \
            or re.search(r"<main[^>]*>(.*?)</main>", html, re.S)
        md = markdownify(m.group(1) if m else html, heading_style="ATX")
        md = re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"
        rel = os.path.relpath(os.path.join(racine, f[:-5] + ".md"), src)
        os.makedirs(os.path.dirname(os.path.join(dst, rel)) or dst, exist_ok=True)
        open(os.path.join(dst, rel), "w", encoding="utf-8").write(md)
        print(rel, len(md.split()))
