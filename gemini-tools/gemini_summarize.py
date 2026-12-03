#!/usr/bin/env python3
"""Résume ou interroge de gros fichiers locaux avec Gemini (contexte très long),
pour éviter de les faire lire par Claude.

Usage : gemini_summarize.py --question "<ce qu'on veut savoir>" FICHIER [FICHIER ...]
        [--max-mots 300] [--modeles gemini-3.5-flash-lite,...]

Exemples : transcriptions de simulation, journaux de banc, longs fichiers de doc.
Refuse les secrets (.env, clés…) et les fichiers listés dans .claude/fichiers-interdits.txt.
Si Gemini filtre le contenu (fiction adulte), utiliser plutôt « ow -f FICHIER ».
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gemini_common as g  # noqa: E402

# Secrets toujours refusés, plus les motifs de .claude/fichiers-interdits.txt (données du projet).
INTERDITS = [".env", "id_rsa", "id_ed25519", "id_ecdsa", ".pem", "/.ssh/", "oauth-token", ".gemini/",
             "/.config/gemini", "credentials", ".netrc", ".npmrc", ".pypirc", "/.aws/", "api_key"]
_liste = Path(__file__).resolve().parents[1] / "fichiers-interdits.txt"
if _liste.exists():
    INTERDITS += [l.strip() for l in _liste.read_text().splitlines() if l.strip() and not l.startswith("#")]
MAX_OCTETS = 3_000_000  # ~750k tokens au total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--question", "-q", required=True)
    ap.add_argument("--max-mots", type=int, default=300)
    ap.add_argument("--modeles", help="ordre des modèles (défaut : flash-lite d'abord)")
    ap.add_argument("fichiers", nargs="+")
    a = ap.parse_args()

    blocs, total = [], 0
    for f in a.fichiers:
        p = Path(f).resolve()
        if any(x in str(p) for x in INTERDITS):
            print(f"Refusé : {f} (données personnelles ou secret).", file=sys.stderr)
            return 2
        data = p.read_text(errors="replace")
        total += len(data.encode())
        if total > MAX_OCTETS:
            print(f"Trop volumineux (> {MAX_OCTETS // 1_000_000} Mo) : découpe la demande.", file=sys.stderr)
            return 2
        blocs.append(f"=== FICHIER {f} ===\n{data}")

    ordre = (a.modeles.split(",") if a.modeles else
             ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.5-flash", "gemini-3.8-flash"])
    cle = f"resume|{a.question}|{a.max_mots}|" + "|".join(
        f"{Path(f).resolve()}:{Path(f).stat().st_mtime_ns}" for f in a.fichiers)
    if (c := g.cache_lire(cle)):
        g.log("réponse en cache")
        print(c)
        return 0

    from google.genai import types
    config = types.GenerateContentConfig(safety_settings=[
        types.SafetySetting(category=c, threshold="BLOCK_NONE") for c in (
            "HARM_CATEGORY_HARASSMENT", "HARM_CATEGORY_HATE_SPEECH",
            "HARM_CATEGORY_SEXUALLY_EXPLICIT", "HARM_CATEGORY_DANGEROUS_CONTENT")
    ])
    prompt = (
        "Tu analyses des fichiers pour un autre LLM (Claude) qui ne les lira pas. "
        f"Réponds en français, en {a.max_mots} mots maximum, en puces factuelles. "
        "Cite les passages importants entre guillemets avec le nom du fichier (et la ligne si possible). "
        "N'invente rien ; dis ce qui manque.\n\n"
        f"Question : {a.question}\n\n" + "\n\n".join(blocs)
    )
    try:
        texte, _, _ = g.generer(prompt, config=config, ordre=ordre)
    except Exception as e:  # noqa: BLE001
        print(f"Erreur : {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    g.cache_ecrire(cle, texte)
    print(texte)
    return 0


if __name__ == "__main__":
    sys.exit(main())
