---
name: routage
description: "Table détaillée « quelle tâche → quel outil ou agent » pour économiser les tokens dans le projet (Gemini, workers OpenCode gratuits, agents Haiku/Sonnet). À charger avant de lancer un agent ou une série de délégations, et quand un skill demande un sous-agent."
---

# Routage des tâches (économie de tokens)

Principe : la session principale (Opus) **décide, conçoit et vérifie**. Tout le reste part vers l'outil le moins cher qui sait le faire. Coût croissant :

1. **Commande directe** dans la session principale : 1 commande dont la sortie est courte (`rtk git status`, `rtk grep` ciblé, lire 50 lignes). Ne pas lancer d'agent pour ça : un agent coûte ~15k tokens de démarrage.
2. **Scripts gratuits ou quasi** (appel Bash direct ou via un agent Haiku) :
   - recherche web : `gemini-research` ;
   - gros fichiers à résumer : `gemini-summarize` ;
   - lecture / petite modification mécanique : `opencode-worker` (`ow`).
3. **Agents Haiku, effort low** : enchaîner plusieurs appels, filtrer, vérifier.
4. **Agents Sonnet, effort medium** : ce qui demande du jugement.
5. **Session principale (Opus)** : conception, décisions, arbitrages, dialogue avec l'utilisateur.

## Table
| Tâche | Où | Modèle |
|---|---|---|
| 1 recherche web rapide | `web_research.py` en Bash direct | Gemini (clé API) |
| Recherche web en plusieurs angles | agent `web-researcher` | Haiku low |
| Trouver où est X dans le code (≤ 2 commandes) | `rtk grep` direct | — |
| Explorer une zone du code, carte des fichiers | agent `code-explorer`, ou `ow --role rapide` | Haiku low / gratuit |
| Résumer journaux, longues docs (`docs/conception.md`) | agent `summarizer` ou `gemini_summarize.py` direct | Gemini flash-lite / gratuit |
| Boilerplate, test simple, renommage mécanique | agent `opencode-dispatcher` (ou `ow --rw` + relecture du diff) | gratuit + Haiku |
| Lancer tests / typage et lire les échecs | agent `test-runner` | Haiku low |
| Suite de tests complète, construction d'image | pile `--cmd` (skill `interface-tests`) | — |
| README, journal, doc mécanique | agent `doc-writer` | Haiku low |
| Exécuter une plage de tâches d'un plan validé | agent `chef-de-chantier` (ou via la pile) | Sonnet medium |
| Une seule tâche isolée (TDD + commit) | agent `implementer` | Sonnet medium |
| Travaux longs ou parallèles, agents de fond | `.claude/pile/pile ajouter …` puis un `pile attendre` en arrière-plan | selon le travail |
| Relecture d'une tâche | agent `reviewer` (une seule passe) | Sonnet medium |
| Connexion, accès, mails, jetons, fichiers reçus, `pcd/` | agent `relecteur-securite`, en plus de `reviewer` | Sonnet high |
| Bug difficile | agent `debugger` | Sonnet medium |
| Esquisse de plan | agent `planificateur` | Sonnet medium |
| Relecture finale d'un gros sujet | agent `architect-reviewer` | Sonnet high |
| Tâche à étapes sans agent dédié | agent `generaliste` | Sonnet medium |
| État de PCD | agent `verif-pcd`, ou `outils/claude/pcd-etat.sh` direct | Haiku low |
| Relire des captures d'écran | agent `verif-visuel` (skill `captures`) | Haiku low |
| Conception, spec, arbitrage, décision | session principale | Opus |

## La pile (`.claude/pile/pile`)
- `ajouter --agent NOM "consigne"` : agent du projet lancé en fond par `claude -p` (modèle et effort du fichier de l'agent ; Opus refusé). `--ow [--rw] [--role rapide]` : worker gratuit. `--cmd "commande"` : shell.
- Écriture dans le dépôt sérialisée d'office (`--rw`, implementer, debugger, doc-writer, generaliste, chef-de-chantier ; `--ecrit` pour forcer). `--apres p003,p004` : dépendances (si l'une échoue, le travail n'est pas lancé). `--delai S` : 2 h par défaut, 8 h pour `--cmd`. Un travail de la pile ne pousse jamais (refusé par le hook).
- Puis **un seul** `pile attendre [IDs]` avec `run_in_background: true` : réveil à la fin, un rapport de 40 lignes au plus par travail (agent : son rapport final ; `--cmd` : 30 dernières lignes).
- `pile etat` (avec le coût de chaque travail et le total), `pile rapport ID [--complet]`, `pile annuler ID`. Dossiers : `.claude/pile/travaux/<id>/` ; coûts dans `.claude/pile/conso.jsonl`.
- `pile pause` / `pile reprendre` ; `pile pause --quota N` : plus rien ne démarre dès que le quota de la semaine atteint N % (relevé de la barre d'état) ; `--quota off` retire le seuil. Ne jamais écrire de script de surveillance à la place.
- Quota atteint : l'agent passe en état `quota`, attend l'heure de reprise (+ 2 min) et repart dans la même conversation (`--resume`), 6 fois au plus.
- Un agent lancé par la pile ne peut pas poser de question : la consigne doit être complète (fichiers, critères, ce qu'il faut rendre).
- Dans une consigne, désigner les données protégées (`acces-bloques.txt`) sans écrire leur chemin, par exemple « la base de l'utilisateur (voir CLAUDE.md) » : un chemin écrit en clair fait demander une confirmation.
- Chef de chantier : **4 tâches au plus** par plage. Captures, PCD et fusion restent à la session principale.
- Exemple : `pile ajouter --agent chef-de-chantier "Plan docs/plans/…md, tâches 1 à 4"` (affiche p012), puis `pile ajouter --cmd --apres p012 "outils/claude/essai.sh tests"`, puis `pile attendre` en arrière-plan.

## Règles
- **La tête n'exécute pas, ne surveille pas, ne tient pas de registre** : elle pose des travaux (chef-de-chantier, pile), attend une fois, lit des rapports courts, décide.
- **Toujours** un `subagent_type` du projet. `Explore`, `Plan`, `general-purpose`, `claude`, `fork` et `code-simplifier` sont bloqués (ils tournent sur Opus) : utiliser `code-explorer`, `planificateur`, `generaliste`. Jamais `model: opus`, jamais d’`effort` supérieur à celui de l’agent.
- Un petit sujet n'a besoin ni de plan ni de chef : le faire directement, ou avec un seul `implementer`, puis `reviewer`.
- Paralléliser les agents en lecture seule ; jamais deux agents qui écrivent les mêmes fichiers (un seul `ow --rw` à la fois, verrou intégré).
- Demander à chaque agent un rapport court et chiffré ; ne pas relire derrière lui ce qu'il a déjà vérifié, sauf diff d'un worker gratuit.
- Gros contenus (journaux, `docs/conception.md`) : jamais lus en entier dans la session principale.
- `agy` (Antigravity) : **ne pas utiliser** (quota trop faible). WebSearch/WebFetch : seulement si le script Gemini échoue.
- Confidentialité : Gemini et OpenCode ne reçoivent que du code et des données fictives. Jamais de mail, de document, de jeton ni de `.env` (`.claude/fichiers-interdits.txt`).
