#!/usr/bin/env python3
"""Compile un ou plusieurs documents LaTeX et ne rend que ce qui est à corriger.

Usage : python3 -I outils/verifier_latex.py resumes/NN-theme/NN-theme.tex [...]
          [--seuil 5]            débordements signalés au-delà de N pt (défaut 5)
          [--rc CHEMIN]          latexmkrc (défaut : <dossier du .tex>/../commun/latexmkrc)
          [--glossaire CHEMIN]   glossaire partagé (défaut : <dossier du .tex>/../commun/glossaire.tex)
          [--apercu DOSSIER]     rend aussi les pages en PNG (pdftoppm -r 50) pour verif-visuel
          [--sans-compiler]      analyse le .log existant sans relancer latexmk
          [--index-max 300]      au-delà de N entrées d'index distinctes : À CORRIGER (défaut 300)
          [--pages-figures]      liste les pages qui portent un tikzpicture, tabularx ou longtable
                                 écrit dans le document : celles à faire regarder en priorité
          [--outdir DOSSIER]     fichiers de compilation ailleurs ; par défaut <racine>/build/<nom>/
                                 si le Makefile de la racine compile avec -outdir, sinon à côté du .tex

Rend au plus une quinzaine de lignes par document ; code de retour 0 si tout est propre.
"""
import argparse
import os
import re
import subprocess
import sys

# Pré-code (latexmk -usepretex) : à chaque \begin d'un environnement surveillé, note dans
# l'.aux « env:fichier:ligne » et la page où il sort (\write différé, donc la vraie page).
ENVS_FIGURES = ("tikzpicture", "tabularx", "longtable")
PRETEX = (r"\def\pglfig#1{\edef\pglw{\noexpand\write\csname @auxout\endcsname{\string\csname"
          r"\space @gobbletwo\string\endcsname{#1:\CurrentFile:\the\inputlineno}{\noexpand\thepage}}}"
          r"\pglw}" + "".join(r"\AddToHook{env/%s/begin}{\pglfig{%s}}" % (e, e) for e in ENVS_FIGURES))


def pages_figures(aux, dossier):
    """{page: [« env l.N »]} pour les environnements écrits dans les sources (pas ceux que
    tcolorbox & co. ouvrent en interne : leur ligne ne contient pas le \begin)."""
    if not os.path.exists(aux):
        return {}
    pages, cache = {}, {}
    for env, fichier, ligne, page in re.findall(
            r"@gobbletwo\\endcsname\{(\w+):([^:{}]*):(\d+)\}\{(\d+)\}",
            open(aux, encoding="latin-1").read()):
        chemin = os.path.join(dossier, fichier)
        if chemin not in cache:
            try:
                cache[chemin] = open(chemin, encoding="utf-8").read().splitlines()
            except OSError:
                cache[chemin] = []
        src, n = cache[chemin], int(ligne)
        if any(f"\\begin{{{env}}}" in src[i] for i in range(max(0, n - 3), min(n, len(src)))):
            etiquette = f"{env} {'' if fichier.endswith(os.path.basename(aux)[:-4] + '.tex') else fichier + ' '}l.{n}"
            if etiquette not in pages.setdefault(int(page), []):
                pages[int(page)].append(etiquette)
    return pages


IGNORES = ("zi4", "datatool", "Token not allowed in a PDF string", "hyperref")


def cles_glossaire(chemin):
    if not chemin or not os.path.exists(chemin):
        return None
    texte = open(chemin, encoding="utf-8").read()
    return set(re.findall(r"\\new(?:glossaryentry|acronym)\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}", texte))


def cles_utilisees(tex):
    texte = open(tex, encoding="utf-8").read()
    # Inclure les fichiers \input / \include du même dossier (parties d'un gros document).
    dossier = os.path.dirname(tex) or "."
    for f in re.findall(r"\\(?:input|include)\{([^}]+)\}", texte):
        p = os.path.join(dossier, f if f.endswith(".tex") else f + ".tex")
        if os.path.exists(p):
            texte += open(p, encoding="utf-8").read()
    motif = r"\\(?:g|gp|G|gls|glspl|Gls|Glspl|acrshort|acrlong|acrfull)\{([^}]+)\}"
    return set(re.findall(motif, texte))


def outdir_auto(dossier, base):
    """<racine>/build/<nom> si le Makefile de la racine (deux niveaux au-dessus) utilise -outdir."""
    racine = os.path.dirname(os.path.dirname(dossier))
    mk = os.path.join(racine, "Makefile")
    if os.path.exists(mk) and "-outdir" in open(mk, encoding="utf-8", errors="replace").read():
        return os.path.join(racine, "build", base)
    return dossier


def analyser(tex, args):
    dossier, nom = os.path.split(os.path.abspath(tex))
    base = os.path.splitext(nom)[0]
    rc = args.rc or os.path.join(dossier, "..", "commun", "latexmkrc")
    lignes, ok = [], True
    sortie = args.outdir or outdir_auto(dossier, base)

    if not args.sans_compiler:
        cmd = ["latexmk", "-silent"] + (["-r", rc] if os.path.exists(rc) else []) \
            + ([f"-outdir={sortie}"] if sortie != dossier else []) \
            + ([f"-usepretex={PRETEX}"] if args.pages_figures else []) + [nom]
        if args.pages_figures:   # latexmk ne recompile pas un PDF à jour : forcer si l'.aux n'a pas les marques
            aux = os.path.join(sortie, base + ".aux")
            if not (os.path.exists(aux) and "@gobbletwo\\endcsname{" in open(aux, encoding="latin-1").read()):
                cmd.insert(1, "-g")
        r = subprocess.run(cmd, cwd=dossier, capture_output=True, text=True)
        if r.returncode != 0:
            ok = False
            lignes.append(f"  ÉCHEC de la compilation (latexmk rend {r.returncode})")

    log = os.path.join(sortie, base + ".log")
    if not os.path.exists(log):
        return False, [f"{tex} : pas de {base}.log"]
    texte = open(log, encoding="latin-1").read()

    # Erreurs (-file-line-error : « ./fichier.tex:123: message »), avec la ligne fautive « l.123 ».
    erreurs = re.findall(r"^(\.?/?[^\s:]+\.tex):(\d+): (.+)$", texte, re.M)
    # Bénin : longtable (\LT@start) fait un \vsplit sur une COPIE de la page pour mesurer la
    # hauteur de l'en-tête ; TeX signale « ignored error: Infinite glue shrinkage found in box
    # being split » quand la table est coupée entre deux pages, sans effet sur le PDF.
    erreurs = [e for e in erreurs if not e[2].startswith("ignored error: Infinite glue")]
    for f, n, msg in erreurs[:5]:
        ok = False
        lignes.append(f"  erreur {os.path.basename(f)}:{n} : {msg.strip()[:110]}")
    if not erreurs:
        for m in re.findall(r"^! (.+)$", texte, re.M)[:3]:
            ok = False
            lignes.append(f"  erreur : {m[:110]}")

    indef = sorted(set(re.findall(r"Reference `([^']+)' on page \d+ undefined", texte)))
    if indef:
        ok = False
        lignes.append(f"  références indéfinies ({len(indef)}) : {', '.join(indef[:8])}")
    multi = sorted(set(re.findall(r"Label `([^']+)' multiply defined", texte)))
    if multi:
        ok = False
        lignes.append(f"  labels en double ({len(multi)}) : {', '.join(multi[:8])}")
    cites = sorted(set(re.findall(r"Citation `([^']+)' .*undefined", texte)))
    if cites:
        ok = False
        lignes.append(f"  citations indéfinies : {', '.join(cites[:8])}")

    debords = []
    for kind, pt, l1, l2 in re.findall(
            r"Overfull \\([hv]box) \(([\d.]+)pt too (?:wide|high)\) .*?lines? (\d+)(?:--(\d+))?", texte):
        if float(pt) > args.seuil:
            debords.append(f"{pt} pt l.{l1}")
    if debords:
        ok = False
        lignes.append(f"  débordements > {args.seuil:g} pt ({len(debords)}) : {', '.join(debords[:8])}")

    defs = cles_glossaire(args.glossaire or os.path.join(dossier, "..", "commun", "glossaire.tex"))
    if defs is not None:
        inconnues = sorted(cles_utilisees(tex) - defs)
        if inconnues:
            ok = False
            lignes.append(f"  clés de glossaire inconnues : {', '.join(inconnues)}")

    autres = [w for w in re.findall(r"^(?:LaTeX|Package \w+) Warning: (.+)$", texte, re.M)
              if not any(i in w for i in IGNORES) and "undefined" not in w
              and "multiply" not in w and "Rerun" not in w]
    if autres:
        lignes.append(f"  autres avertissements ({len(autres)}), ex. : {autres[0][:90]}")

    # Le chemin (long avec -outdir) peut couper la ligne à 79 caractères : on recolle.
    m = re.search(r"Output written on .*?\((\d+) pages?", texte.replace("\n", ""), re.S)
    pages = m.group(1) if m else "?"
    if args.apercu and ok is not None:
        os.makedirs(args.apercu, exist_ok=True)
        pdf = os.path.join(sortie, base + ".pdf")
        if os.path.exists(pdf):
            subprocess.run(["pdftoppm", "-r", "50", "-png", pdf, os.path.join(args.apercu, base)])
            lignes.append(f"  aperçus PNG : {args.apercu}/{base}-*.png")
    idx = os.path.join(sortie, base + ".idx")
    if os.path.exists(idx):
        entrees = set(re.findall(r"\\indexentry\{([^|}]*)", open(idx, encoding="latin-1").read()))
        etat = ""
        if len(entrees) > args.index_max:
            ok, etat = False, f" : au-delà de {args.index_max}, garder les notions qu'on cherche vraiment"
        lignes.append(f"  index : {len(entrees)} entrées distinctes{etat}")
    if args.pages_figures:
        figs = pages_figures(os.path.join(sortie, base + ".aux"), dossier)
        if figs:
            lignes.append("  pages à regarder (figures, tableaux) : " + ", ".join(
                f"{p} ({' ; '.join(figs[p])})" for p in sorted(figs)))
        else:
            lignes.append("  pages à regarder : aucune figure ni tableau large repéré")
    tete = f"{'OK ' if ok else 'À CORRIGER'} {tex} ({pages} pages)"
    return ok, [tete] + lignes


def main():
    p = argparse.ArgumentParser()
    p.add_argument("tex", nargs="+")
    p.add_argument("--seuil", type=float, default=5.0)
    p.add_argument("--rc")
    p.add_argument("--glossaire")
    p.add_argument("--apercu")
    p.add_argument("--sans-compiler", action="store_true")
    p.add_argument("--outdir")
    p.add_argument("--pages-figures", action="store_true")
    p.add_argument("--index-max", type=int, default=300)
    args = p.parse_args()
    tout_ok = True
    for tex in args.tex:
        ok, lignes = analyser(tex, args)
        tout_ok &= ok
        print("\n".join(lignes))
    sys.exit(0 if tout_ok else 1)


if __name__ == "__main__":
    main()
