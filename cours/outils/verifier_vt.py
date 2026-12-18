#!/usr/bin/env python3
"""Vérifie les horodatages \\vt{mm:ss} d'un résumé LaTeX par rapport aux transcriptions.

Usage : python3 -I outils/verifier_vt.py resumes/NN-x/NN-x.tex [TRANSCRIPTION.txt ...]
                [--tout] [--transcriptions DOSSIER]

Sans transcription donnée, prend transcriptions/NN-*.txt et transcriptions/NN[a-z]-*.txt
(NN = numéro du résumé). Les transcriptions ont des paragraphes « [mm:ss] texte »
(ou « [h:mm:ss] »).

Pour chaque \\vt{…} du résumé :
  ERREUR       horodatage au-delà de la fin de toutes les vidéos, ou format illisible,
               ou intervalle \\vt{a}--\\vt{b} à l'envers ;
  approximatif l'horodatage tombe au milieu d'un paragraphe (on cite d'habitude le début) ;
  OK           c'est le début d'un paragraphe (ou la fin d'un intervalle \vt{a}--\vt{b}).
Chaque ligne signalée montre le texte du résumé autour du \\vt et le début du paragraphe
de la transcription, pour juger d'un coup d'œil si le renvoi est le bon.
--tout affiche aussi les OK (utile au relecteur pour comparer le fond).

Code de retour : 0 sans erreur, 1 s'il y a au moins une ERREUR, 2 si rien à vérifier.
"""
import argparse
import re
import sys
from pathlib import Path

VT = re.compile(r"\\vt\{([^}]*)\}")
PARA = re.compile(r"^\[(\d+(?::\d+){1,2})\]\s*(.*)")
INTERVALLE = re.compile(r"\\vt\{([^}]*)\}\s*--+\s*\\vt\{([^}]*)\}")


def secondes(texte):
    morceaux = texte.strip().split(":")
    if not 2 <= len(morceaux) <= 3 or not all(m.isdigit() for m in morceaux):
        return None
    s = 0
    for m in morceaux:
        s = s * 60 + int(m)
    return s


def lire_transcription(chemin):
    """Liste triée de (début en s, texte du paragraphe) ; durée annoncée si présente."""
    paras, duree = [], None
    for ligne in chemin.read_text(encoding="utf-8", errors="replace").splitlines():
        m = PARA.match(ligne)
        if m:
            t = secondes(m.group(1))
            if t is not None:
                paras.append((t, m.group(2)))
        elif ligne.startswith("# Durée"):
            duree = secondes(ligne.split(":", 1)[1])
    paras.sort()
    if duree is None and paras:
        duree = paras[-1][0] + 90
    return paras, duree


def trouver(paras, t):
    """Indice du paragraphe qui contient t (dernier début <= t), ou None."""
    idx = None
    for i, (debut, _) in enumerate(paras):
        if debut <= t:
            idx = i
        else:
            break
    return idx


def extrait(texte, n=90):
    texte = " ".join(texte.split())
    return texte if len(texte) <= n else texte[: n - 1] + "…"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("tex", type=Path)
    ap.add_argument("transcriptions", nargs="*", type=Path)
    ap.add_argument("--tout", action="store_true", help="afficher aussi les horodatages OK")
    ap.add_argument("--transcriptions", dest="dossier", type=Path, default=Path("transcriptions"))
    args = ap.parse_args()

    if not args.tex.is_file():
        sys.exit(f"Fichier introuvable : {args.tex}")
    fichiers = list(args.transcriptions)
    if not fichiers:
        num = re.match(r"(\d+)", args.tex.stem)
        if num and args.dossier.is_dir():
            n = num.group(1)
            fichiers = sorted(p for p in args.dossier.glob(f"{n}*.txt")
                              if re.match(rf"{n}[a-z]?-", p.name))
    if not fichiers:
        print(f"Aucune transcription pour {args.tex.name} (donner les fichiers en argument).")
        sys.exit(2)

    videos = {}
    for f in fichiers:
        paras, duree = lire_transcription(f)
        if paras:
            videos[f.stem] = (paras, duree)
    if not videos:
        sys.exit("Les transcriptions ne contiennent aucun paragraphe [mm:ss].")

    lignes = args.tex.read_text(encoding="utf-8").splitlines()
    erreurs = approx = ok = 0
    sortie = []
    for num, ligne in enumerate(lignes, 1):
        code = ligne.split("%", 1)[0] if not ligne.lstrip().startswith("%") else ""
        if not code:
            continue
        fins = set()
        for m in INTERVALLE.finditer(code):
            fins.add(m.start(2) - len("\\vt{"))
            a, b = secondes(m.group(1)), secondes(m.group(2))
            if a is not None and b is not None and a > b:
                erreurs += 1
                sortie.append(f"ERREUR l.{num} intervalle à l'envers : {m.group(0)}")
        for m in VT.finditer(code):
            brut = m.group(1)
            if brut.strip() in ("mm:ss", "h:mm:ss"):
                continue
            t = secondes(brut)
            contexte = extrait(code[max(0, m.start() - 70): m.start()], 70)
            if t is None:
                erreurs += 1
                sortie.append(f"ERREUR l.{num} \\vt{{{brut}}} illisible   « …{contexte} »")
                continue
            exacts, dedans = [], []
            for nom, (paras, duree) in videos.items():
                if duree is not None and t > duree:
                    continue
                i = trouver(paras, t)
                if i is None:
                    continue
                (exacts if paras[i][0] == t else dedans).append((nom, paras[i]))
            if not exacts and not dedans:
                erreurs += 1
                sortie.append(f"ERREUR l.{num} \\vt{{{brut}}} après la fin de toutes les vidéos "
                              f"({', '.join(videos)})   « …{contexte} »")
                continue
            if exacts or m.start() in fins:   # une fin d'intervalle tombe souvent en plein paragraphe
                ok += 1
                cands = exacts or dedans
                if not args.tout:
                    continue
                etat = "OK" 
            else:
                approx += 1
                etat, cands = "approximatif", dedans
            sortie.append(f"{etat} l.{num} \\vt{{{brut}}}   résumé : « …{contexte} »")
            for nom, (debut, texte) in cands[:3]:
                mm = f"{debut // 60:02d}:{debut % 60:02d}"
                sortie.append(f"      {nom} [{mm}] {extrait(texte)}")

    print("\n".join(sortie))
    total = erreurs + approx + ok
    print(f"\n{args.tex.name} : {total} horodatages, {ok} OK, {approx} approximatifs, "
          f"{erreurs} erreurs ; vidéos : {', '.join(videos)}")
    sys.exit(1 if erreurs else 0)


if __name__ == "__main__":
    main()
