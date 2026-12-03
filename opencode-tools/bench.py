#!/usr/bin/env python3
"""Banc rapide des workers OpenCode gratuits (lecture seule, 3 tâches par modèle).

Usage : python3 -I .claude/opencode-tools/bench.py [nom ...]
Résultats : .claude/opencode-tools/bench-resultats.md (+ logs/bench.jsonl)
Sert à ranger les modèles en « capable » / « rapide » dans models.json.
"""
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ow  # noqa: E402

ROOT = ow.ROOT

def verite_t1():
    d = ROOT / "src/domain/director"
    return str(len([p for p in d.glob("*.ts") if not p.name.endswith(".test.ts")]))

TACHES = [
    ("lecture",
     "Combien de fichiers .ts, sans compter les .test.ts, se trouvent directement dans src/domain/director ? Réponds par le nombre seul.",
     lambda r: r.strip().strip("`*. ") == verite_t1()),
    ("recherche",
     "Dans quel fichier du dépôt est définie la fonction exportée selectModelSlot, et quelle est la valeur par défaut de son paramètre seuil ? Réponds sous la forme : chemin ; valeur.",
     lambda r: "src/domain/model/select.ts" in r and re.search(r"\b4\b", r) is not None),
    ("code",
     "Sans lire ni modifier de fichier : écris une fonction JavaScript (pas TypeScript) nommée compterMots(texte) qui renvoie un objet {mot: nombre d'occurrences}. "
     "Les mots sont mis en minuscules, la ponctuation est ignorée, les accents et apostrophes internes sont conservés (« l'été » reste un mot). "
     "Réponds uniquement par le code dans un bloc ```js.",
     None),
]

TEST_CODE = r"""
const r = compterMots("L'été, l'été ! Été... Ça va ? ça VA.");
const ok = r["l'été"] === 2 && r["été"] === 1 && r["ça"] === 2 && r["va"] === 2 && Object.keys(r).length === 4;
console.log(ok ? "OK" : "KO " + JSON.stringify(r));
"""

def verif_code(rep):
    m = re.search(r"```(?:js|javascript)?\s*\n(.*?)```", rep, re.S)
    code = m.group(1) if m else rep
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "t.js"
        f.write_text(code + "\n" + TEST_CODE)
        try:
            out = subprocess.run(
                ["node", "--experimental-permission", f"--allow-fs-read={f}", str(f)],
                capture_output=True, text=True, timeout=10,
            ).stdout
        except subprocess.TimeoutExpired:
            return False
    return out.strip().startswith("OK")


def main():
    noms = sys.argv[1:] or list(ow.MODELS)
    lignes = []
    for nom in noms:
        res = []
        for (tache, consigne, verif) in TACHES:
            texte, motif, duree = ow.essai(f"ro-{nom}", consigne, [], 240)
            if texte is None:
                ok = None
            else:
                ok = verif(texte) if verif else verif_code(texte)
            res.append((tache, ok, round(duree), (motif or "")[:80]))
            ow.journal({"bench": True, "agent": f"ro-{nom}", "tache": tache, "ok": ok, "duree": round(duree, 1), "motif": motif})
            print(nom, tache, ok, round(duree), (motif or "")[:80], flush=True)
        score = sum(1 for r in res if r[1])
        dispo = sum(1 for r in res if r[1] is not None)
        tmoy = round(sum(r[2] for r in res) / len(res))
        lignes.append((nom, score, dispo, tmoy, res))
    lignes.sort(key=lambda l: (-l[1], l[3]))
    md = ["# Banc des workers OpenCode gratuits", "",
          f"Date : {time.strftime('%d/%m/%Y %H:%M')}. 3 tâches : lecture (compter des fichiers), recherche (fonction + valeur), code (fonction JS testée par node).", "",
          "| Modèle | Réussites | Répond | Durée moy. (s) | Détail |", "|---|---|---|---|---|"]
    for nom, score, dispo, tmoy, res in lignes:
        det = " ; ".join(f"{t}: {'✓' if ok else ('✗' if ok is False else 'erreur')} {d}s" + (f" ({m})" if m else "") for t, ok, d, m in res)
        md.append(f"| {nom} | {score}/3 | {dispo}/3 | {tmoy} | {det} |")
    (Path(__file__).parent / "bench-resultats.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
