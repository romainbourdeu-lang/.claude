#!/usr/bin/env python3
"""Compile un ou plusieurs documents LaTeX et ne rend que ce qui est à corriger.

Usage : python3 -I outils/verifier_latex.py resumes/NN-theme/NN-theme.tex [...]
          [--seuil 5]            débordements signalés au-delà de N pt (défaut 5)
          [--rc CHEMIN]          latexmkrc (défaut : <dossier du .tex>/../commun/latexmkrc)
          [--glossaire CHEMIN]   glossaire partagé (défaut : <dossier du .tex>/../commun/glossaire.tex)
          [--apercu DOSSIER]     rend aussi les pages en PNG (pdftoppm -r 50) pour verif-visuel
          [--sans-compiler]      analyse le .log existant sans relancer latexmk
          [--outdir DOSSIER]     fichiers de compilation ailleurs ; par défaut <racine>/build/<nom>/
                                 si le Makefile de la racine compile avec -outdir, sinon à côté du .tex

Rend au plus une quinzaine de lignes par document ; code de retour 0 si tout est propre.
"""
import argparse
import os
import re
import subprocess
import sys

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
            + ([f"-outdir={sortie}"] if sortie != dossier else []) + [nom]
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
    args = p.parse_args()
    tout_ok = True
    for tex in args.tex:
        ok, lignes = analyser(tex, args)
        tout_ok &= ok
        print("\n".join(lignes))
    sys.exit(0 if tout_ok else 1)


if __name__ == "__main__":
    main()
