#!/usr/bin/env python3
"""Usage : python3 -I outils/verifier_gls.py resumes/commun/glossaire.tex doc.tex [...]
Affiche les clés \\g{..}, \\gp{..}, \\G{..}, \\gls{..}, \\glspl{..} absentes du glossaire."""
import re, sys
defs = set(re.findall(r'\\new(?:glossaryentry|acronym)\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}',
                      open(sys.argv[1], encoding='utf-8').read()))
ko = 0
for f in sys.argv[2:]:
    for k in re.findall(r'\\(?:g|gp|G|gls|glspl|Gls|Glspl|acrshort|acrlong|acrfull)\{([^}]+)\}',
                        open(f, encoding='utf-8').read()):
        if k not in defs:
            print(f"{f}: clé inconnue « {k} »"); ko = 1
sys.exit(ko)
