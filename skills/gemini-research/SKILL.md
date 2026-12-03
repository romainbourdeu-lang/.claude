---
name: gemini-research
description: "Recherche web via le script Gemini (clé API, cascade de modèles, DuckDuckGo) avec synthèse sourcée. À utiliser pour toute information externe ou récente au lieu de WebSearch/WebFetch."
allowed-tools: Bash(.claude/.venv/bin/python .claude/gemini-tools/web_research.py *)
---

# Recherche web par Gemini

1. Découpe le besoin en 1 à 4 requêtes **courtes, en mots-clés anglais** (ex. `"SillyTavern DRY sampler settings"`). DuckDuckGo répond mieux aux mots-clés qu'aux phrases.
2. Pour chaque requête (l'une après l'autre) :
   `.claude/.venv/bin/python .claude/gemini-tools/web_research.py "<requête>"`
   - `--profond` : 8 sources et pages plus longues (sujet pointu ou sources contradictoires).
   - `--sans-cache` : ignorer le cache de 24 h.
   - Les lignes `[gemini] …` sur stderr sont des diagnostics (modèle utilisé, cache, échecs).
3. Garde les citations `[Source X]` et les URLs. Croise deux sources pour un chiffre ou une version important.
4. Rends une synthèse unique, structurée, sans copier le texte brut.

## Pannes
- Le script ne bloque jamais plus de ~30 s par modèle : il passe au modèle suivant (`gemini-3.8-flash` → `3.5-flash` → `3.5-flash-lite` → `3.1-flash-lite`) et met de côté 10 min un modèle saturé.
- « Aucun résultat » : reformule en mots-clés plus courts.
- Échec total : rapporte le message d'erreur. **N'utilise pas** `agy` (quota Antigravity trop faible) ; WebSearch/WebFetch seulement si la session principale l'autorise explicitement.
