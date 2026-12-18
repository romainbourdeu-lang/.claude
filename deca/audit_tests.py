#!/usr/bin/env python3
"""Audit statique de la base de tests .deca (rien n'est compilé ni lancé).

    python3 -I .claude/deca/audit_tests.py            # bilan court
    python3 -I .claude/deca/audit_tests.py --detail   # + les fichiers de chaque problème
    python3 -I .claude/deca/audit_tests.py --regles   # + règles contextuelles du poly sans test

Vérifie, pour chaque .deca de projet/src/test/deca/ :
  - rangement : <syntax|context>/<valid|invalid>/ ou codegen/<valid|invalid|perf|interactive>/,
    puis <provided|unprovided>/… ;
  - en-tête [Tests] §3.2 : Description, Resultats, Historique ;
  - invalid : « Ligne N » annoncée, N dans le fichier et sur une ligne de code ;
  - context/invalid : règle citée (« règle 3.24 », « (3.24) ») ;
  - codegen/valid, codegen/perf, codegen/interactive : NOM.res présent ;
  - doublons : même programme (sans commentaires ni blancs) dans la même étape/sorte.
Les tests provided/ (enseignants) sont comptés mais pas jugés.
"""
import argparse
import collections
import hashlib
import os
import re
import subprocess
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(ICI))
SORTES = {"syntax": ("valid", "invalid"), "context": ("valid", "invalid"),
          "codegen": ("valid", "invalid", "perf", "interactive")}
AVEC_RES = ("codegen/valid", "codegen/perf", "codegen/interactive")

R_LIGNE = re.compile(r"^//.*\bLigne\s*:?\s*(\d+)", re.I)
R_REGLE = re.compile(r"r[eè]gles?\s*:?\s*\(?\s*(\d+\.\d+)|\((\d+\.\d+)\)", re.I)
R_CHAMP = {
    "Description": re.compile(r"^//\s*Description\s*:", re.I),
    "Resultats": re.compile(r"^//\s*R[ée]sultats?\s*:", re.I),
    "Historique": re.compile(r"^//\s*Historique\s*:", re.I),
}


def lire(chemin):
    with open(chemin, encoding="utf-8", errors="replace") as f:
        return f.read().splitlines()


def corps(lignes):
    """Le programme sans commentaires ni blancs, pour repérer les doublons."""
    texte = "\n".join(re.sub(r"//.*", "", l) for l in lignes)
    texte = re.sub(r"/\*.*?\*/", "", texte, flags=re.S)
    return re.sub(r"\s+", "", texte)


def regles_du_poly():
    """Numéros (N.M) du chapitre [SyntaxeContextuelle] (p. 73-96)."""
    poly = os.path.join(ICI, "poly.py")
    sortie = subprocess.run([sys.executable, "-I", poly, "page", "73", "96"],
                            capture_output=True, text=True).stdout
    return sorted({m for m in re.findall(r"\((\d+\.\d+)\)", sortie)},
                  key=lambda r: tuple(map(int, r.split("."))))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--projet", default=os.path.join(RACINE, "projet"))
    ap.add_argument("--detail", action="store_true", help="lister les fichiers de chaque problème")
    ap.add_argument("--regles", action="store_true", help="règles contextuelles du poly sans test")
    a = ap.parse_args()

    base = os.path.join(a.projet, "src", "test", "deca")
    if not os.path.isdir(base):
        sys.exit(f"introuvable : {base}")

    compte = collections.Counter()      # (etape/sorte, provenance) -> n
    themes = collections.defaultdict(collections.Counter)
    problemes = collections.defaultdict(list)
    corps_vus = collections.defaultdict(list)
    regles_citees = collections.defaultdict(list)
    total = 0

    for dossier, _, fichiers in os.walk(base):
        for nom in sorted(fichiers):
            if not nom.endswith(".deca"):
                continue
            total += 1
            chemin = os.path.join(dossier, nom)
            rel = os.path.relpath(chemin, base)
            parts = rel.split(os.sep)
            etape = parts[0]
            sorte = parts[1] if len(parts) > 2 else "?"
            prov = parts[2] if len(parts) > 3 else "?"
            cle = f"{etape}/{sorte}"
            compte[(cle, prov)] += 1
            if len(parts) > 4:
                themes[cle][parts[3]] += 1

            if sorte not in SORTES.get(etape, ()) or prov not in ("provided", "unprovided"):
                problemes["rangement hors <etape>/<sorte>/<provided|unprovided>/"].append(rel)
            if prov == "provided":
                continue

            lignes = lire(chemin)
            entete = [l for l in lignes[:40] if l.startswith("//")]
            for champ, motif in R_CHAMP.items():
                if not any(motif.match(l) for l in entete):
                    problemes[f"en-tête sans « {champ} : »"].append(rel)

            if sorte == "invalid" and etape in ("syntax", "context", "codegen"):
                m = next((R_LIGNE.match(l) for l in entete if R_LIGNE.match(l)), None)
                if not m:
                    problemes["invalid sans « Ligne N » dans Resultats"].append(rel)
                else:
                    n = int(m.group(1))
                    if not 1 <= n <= len(lignes):
                        problemes["« Ligne N » hors du fichier"].append(f"{rel} (N={n})")
                    elif not lignes[n - 1].strip() or lignes[n - 1].lstrip().startswith("//"):
                        problemes["« Ligne N » sur un blanc ou un commentaire"].append(f"{rel} (N={n})")

            cites = {x or y for l in entete for x, y in R_REGLE.findall(l)}
            for r in cites:
                regles_citees[r].append(rel)
            if cle == "context/invalid" and not cites:
                problemes["context/invalid sans règle citée"].append(rel)

            if cle in AVEC_RES:
                if not os.path.exists(chemin[:-5] + ".res"):
                    problemes["sans .res (le test est ignoré)"].append(rel)

            c = corps(lignes)
            if c:
                corps_vus[(cle, hashlib.sha1(c.encode()).hexdigest())].append(rel)

    for groupe in corps_vus.values():
        if len(groupe) > 1:
            problemes["doublons (même programme)"].append(" = ".join(groupe))

    print(f"{total} tests .deca dans {os.path.relpath(base, RACINE)}")
    print(f"{'':18}{'provided':>9}{'unprovided':>11}   thèmes (unprovided)")
    for cle in sorted({k for k, _ in compte}):
        th = ", ".join(f"{t} {n}" for t, n in themes[cle].most_common(6))
        print(f"{cle:18}{compte[(cle, 'provided')]:>9}{compte[(cle, 'unprovided')]:>11}   {th}")
    for etape in ("syntax", "context", "codegen"):
        for sorte in ("valid", "invalid"):
            if compte[(f"{etape}/{sorte}", "unprovided")] == 0:
                print(f"{etape + '/' + sorte:18}  aucun test à nous")

    print()
    if not problemes:
        print("Aucun problème trouvé dans les tests unprovided.")
    for titre, liste in sorted(problemes.items(), key=lambda kv: -len(kv[1])):
        print(f"- {titre} : {len(liste)}")
        if a.detail:
            for x in liste[:200]:
                print(f"    {x}")
    print(f"\nRègles citées dans les en-têtes : {len(regles_citees)}"
          + (f" ({', '.join(sorted(regles_citees, key=lambda r: tuple(map(int, r.split('.')))))})"
             if regles_citees else ""))

    if a.regles:
        poly = regles_du_poly()
        if not poly:
            print("Règles du poly : extraction impossible (pdftotext ? poly absent ?)")
        else:
            manque = [r for r in poly if r not in regles_citees]
            print(f"Règles du poly [SyntaxeContextuelle] : {len(poly)} ; sans test qui les cite : {len(manque)}")
            print("  " + ", ".join(manque))
    return 0


if __name__ == "__main__":
    sys.exit(main())
