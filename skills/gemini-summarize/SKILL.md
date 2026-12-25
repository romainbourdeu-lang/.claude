---
name: gemini-summarize
description: "Résumer ou interroger de gros fichiers locaux (journaux, longues docs, code) avec Gemini à long contexte au lieu de les lire dans Claude."
allowed-tools: Bash(.claude/.venv/bin/python .claude/gemini-tools/gemini_summarize.py *), Bash(.claude/opencode-tools/ow *)
---

# Résumer de gros fichiers sans les lire

1. Pose une **question précise** (ce que la session principale doit décider), pas « résume ».
2. Lance :
   `.claude/.venv/bin/python .claude/gemini-tools/gemini_summarize.py -q "<question>" [--max-mots 300] <fichier> [<fichier> …]`
   - Plusieurs fichiers d'un coup : Gemini les compare (ex. deux journaux de tests).
   - Jusqu'à ~3 Mo au total ; au-delà, découpe.
   - Cache automatique tant que les fichiers ne changent pas.
3. Si Gemini **refuse le contenu** ou échoue :
   `.claude/opencode-tools/ow --role rapide -f <fichier> "<question>. Réponds en 300 mots max avec citations."`
4. Vérifie 1 ou 2 citations clés avec `rtk grep` avant de les rapporter.

## Interdits
- Jamais de secrets ni de fichiers listés dans `.claude/fichiers-interdits.txt` (données personnelles) : le script les refuse. Jamais de mail ni de document de Romain, même anonymisé.
- Ne relis pas le fichier entier toi-même : c'est tout l'intérêt.
