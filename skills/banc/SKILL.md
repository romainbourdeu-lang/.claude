---
name: banc
description: "Lancer et suivre un banc LLM, une simulation longue, un banc d'images ou un build d'installateur Conv'IA (tâche détachée, journal, arrêt propre, report des résultats)."
---

# Bancs et tâches longues (Conv'IA)

Référence complète : `docs/dev-environment.md` (section « Tests avec de vrais modèles et bancs »).

## Règles
- Par la pile : `.claude/pile/pile ajouter --cmd --gpu --nom "<nom>" "<script>"` (sans redirection : le journal complet va dans `.claude/pile/travaux/<id>/sortie.log`) puis un seul `pile attendre <ID>` en arrière-plan (le rapport donne les 30 dernières lignes). Pas de `sleep` ni de `tail` répétés.
- Sans la pile : `nohup setsid <script> > <log> 2>&1 < /dev/null &`, puis `run_in_background` sur une attente de fin (`while kill -0 PID; do sleep 30; done`), jamais de sondage à la main.
- Modèles des bancs : **Cydonia 24B IQ3_M** (`cydonia-iq3`) et **Rocinante-X 12B** (`rocinante`). Jamais Mistral Nemo.
- `C:\ConvIA\models` et `%APPDATA%\ConvIA` en lecture seule.
- Arrêt : serveur Windows **par PID** (jamais `Stop-Process -Name`) ; Linux `pkill -x llama-server`. Jamais `pkill -f`.
- Ne jamais tuer vitest avec `timeout` (workers orphelins ~3,5 Go).
- WSL est plafonné à 12 Go : un 24B tourne côté Windows (`tests/llm/bench/run-model-win.sh`).
- L'utilisateur ne voit pas les tâches de fond : dire où en est la tâche à chaque point d'étape.

## Commandes usuelles
| But | Commande |
|---|---|
| Banc de groupe | `EXTRA_ARGS="-ctk q8_0 -ctv q8_0" nohup setsid tests/llm/bench/run-groupe.sh <phase> cydonia-iq3 rocinante > tests/llm/out/groupe/run-<phase>.log 2>&1 < /dev/null &` |
| Modèle Windows | `tests/llm/bench/run-model-win.sh <nom> <chemin Windows .gguf> <ngl> <ctx> [args]` |
| LLM de dev WSL (12B) | `scripts/dev-llama.sh <modèle.gguf> 8089 8192` (ajouter `-ctk q8_0 -ctv q8_0` comme l'appli) |
| Tests réels | `LLAMA_URL=http://127.0.0.1:8089 npm run test:llm` |
| Installateur | `nohup setsid scripts/build-windows.sh > /tmp/build.log 2>&1 < /dev/null &` |

## Résultats
- Sorties brutes dans `tests/llm/out/` (non versionné). Recopier l'utile dans `docs/benchmarks/AAAA-MM-JJ-sujet/` et écrire la synthèse `docs/benchmarks/AAAA-MM-JJ-sujet.md`.
- Transcriptions longues : ne pas les lire dans la session principale → skill `gemini-summarize` (agent `summarizer`).
