---
name: essai-conversation
description: "Protocole pour tester le réalisme des conversations de Conv'IA avec un vrai modèle : niveaux d'essai, scénarios, transcriptions, mesures, notation par l'agent juge-conversation, comparaison avant/après. À utiliser pour tout travail sur la qualité des réponses (répétitions, tourner en rond, voix des personnages, roleplay, mode Histoire)."
---

# Essayer des conversations

## 4 niveaux, du moins cher au plus cher
| Niveau | Quoi | GPU | Quand |
|---|---|---|---|
| 0 | `npx vitest run -c vitest.outils.config.ts` → prompts réellement envoyés (`tests/llm/out/prompts/`, skill `prompt-llm`) | non | après toute modification de prompt, avant tout essai réel |
| 1 | `LLAMA_URL=$(scripts/llm.sh url) LLAMA_CTX=8192 npm run test:llm` → 3-4 scénarios courts (`tests/llm/conversation.e2e.test.ts`, `v2.e2e.test.ts`), transcriptions `tests/llm/out/*.txt` | oui | vérifier qu'on n'a rien cassé |
| 2 | Banc de groupe `tests/llm/bench/run-groupe.sh` (skill `banc`) → `metrics.json` + transcriptions | oui | mesurer régisseur, fils, répétitions, latence |
| 3 | Simulation longue (50 à 100 tours, utilisateur simulé) | oui | diagnostic du réalisme, comparaison de variantes |

Le niveau 3 existe : `tests/llm/sim/` (détails et ajout de variante : `tests/llm/sim/README.md`). Lancement détaché :
```bash
nohup setsid tests/llm/sim/run-sim.sh <rocinante|cydonia-iq3> <variante> <msg-groupe,msg-prive,scene-groupe,scene-prive,scene-secret> [tours=50] [runs=1] > tests/llm/out/sim-run.log 2>&1 < /dev/null &
npx vite-node tests/llm/sim/compare.ts <dossier> <dossier>     # tableau Markdown de plusieurs essais
npx vite-node tests/llm/sim/recalc.ts <dossier>                # recalculer metrics.json
```
- Sorties dans `tests/llm/out/sim/<AAAA-MM-JJ>-<scénario>-<modèle>-<variante>-r<run>/` : `transcript.txt`, `messages.json`, `threads.jsonl`, `turns.jsonl`, `calls.jsonl`, `metrics.json`, `params.json`.
- Variantes (échantillonnage, retouches de prompt) dans `tests/llm/sim/variants.ts`, sans toucher à `src/`. Utilisateur simulé « Max » : directives tirées par un RNG à graine (`SIM_SEED`), reproductible.
- Un scénario 50 tours dure environ 20 à 30 min sur Rocinante : toujours détaché.

## Mesures standard (`metrics.json`)
- **Répétition** : part de 3-grammes et 4-grammes déjà vus chez le même personnage ; débuts de réplique répétés ; tics (expressions revenant > N fois).
- **Stagnation** : tours depuis le dernier changement de sujet ou de décision (s'appuyer sur le fil local).
- **Initiative** : propositions, décisions, actions, événements par tranche de 10 tours.
- **Questions directes** sans réponse.
- **Latence** : attente avant la première réponse, tokens/s, longueur des réponses.
- **Erreurs** : JSON invalide, réplique volée (`Nom :` d'un autre), français (heuristique `frenchRatio` de `tests/llm/helpers.ts`).

## Juger la qualité
- Ne **jamais** lire une transcription entière dans la session principale.
- Agent **`juge-conversation`** : note selon `.claude/skills/essai-conversation/grille.md` et rend notes + pires extraits.
- Comparer deux variantes : même scénario, même graine, **au moins 2 essais par variante** (forte variance), juge appelé sur les deux en une fois.
- **Comparer deux versions** (avant/après) : le juge note l'ancienne et la nouvelle transcription **en A/B dans le même appel** (méthode fixe de l'agent). Ne jamais mettre côte à côte des notes de deux jours différents : la variation du modèle qui note dépasse souvent l'écart réel. Les transcriptions du banc d'une version servent de référence à la suivante : les garder dans `tests/llm/out/` (ou les nommer dans `docs/benchmarks/`).
- La consigne donnée au juge dit **quoi** noter (fichiers, A/B ou note seule), jamais **comment** : la méthode est fixée dans l'agent.
- Itérer sur Rocinante (rapide), confirmer sur **Orion** (modèle mis en avant depuis la v4.0) et sur **Cydonia IQ3_M** (en option).

## Banc de réalisme
Avant chaque version : les 5 scénarios (msg-prive, msg-groupe, scene-prive, scene-groupe, scene-secret) puis la comparaison des mesures. Refuse de démarrer si un serveur de test tourne.
`nohup setsid tests/llm/sim/banc-realisme.sh <modèle> [variante=base] [tours=20] > tests/llm/out/banc-realisme.log 2>&1 < /dev/null &`
Puis faire noter les transcriptions par `juge-conversation`.

## Rapporter
Tableau avant/après (mesures + notes du juge), 2-3 extraits courts qui illustrent la différence, conclusion en une phrase. Résultats durables : `docs/benchmarks/AAAA-MM-JJ-sujet.md` (+ dossier des données).
