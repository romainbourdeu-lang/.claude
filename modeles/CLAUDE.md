# <Nom du projet> : guide de l'agent

<Ce qu'est le produit, pour qui, en quelques lignes.>

## Règles du projet
- <Langue des réponses, des commits et du code.>
- <Dossiers ou fichiers en lecture seule, données à ne jamais toucher.>
- <Commandes interdites ou à préfixer.>
- **Tâches longues** (tests lents, build, bancs) : les poser dans la pile (`.claude/pile/pile ajouter --cmd "<script>"`), puis un seul `pile attendre` en arrière-plan.

## Commandes
| But | Commande |
|---|---|
| Tests | <…> |
| Typage / lint | <…> |
| Build | <…> |

## Façon de travailler
- **Cycle d'une version** : spec validée → plan `docs/plans/AAAA-MM-JJ-sujet.md` (ajouter « (mécanique) » au titre des tâches sans jugement) → exécution tâche par tâche en TDD, journal à côté du plan → relecture finale par `architect-reviewer`.
- **Commits** : <format>, un commit par tâche pendant l'exécution d'un plan.

## Routage et économie de tokens
La session principale (Opus) conçoit, décide et vérifie. Le reste part vers l'outil le moins cher qui sait le faire. Détail : skill **`routage`** (à charger avant de lancer des agents).

- **Exécuter un plan validé** : confier une plage de tâches (**4 au plus**) à l'agent **`chef-de-chantier`** (Sonnet). Il fait tout faire par `implementer` ou `ow`, jamais lui-même. Un banc, un essai réel ou un build long ne vont jamais dans une plage du chef : travail à part dans la pile (`--cmd [--gpu]`), puis la plage suivante `--apres`. Il gère implementer, reviewer, corrections, journal, commits, puis rend 20 lignes. La tête ne lance pas elle-même implementer et reviewer tâche par tâche.
- **Travaux longs ou en parallèle** : la **pile**, `.claude/pile/pile ajouter (--agent NOM | --ow [--rw] | --cmd) [--gpu] [--apres ID] [--nom …] "consigne"`, puis **un seul** `.claude/pile/pile attendre` lancé en arrière-plan. `pile etat`, `pile rapport ID`, `pile annuler ID`, `pile pause`, `pile pause --quota N` (pause automatique à N % du quota de la semaine), `pile reprendre`.
- **Jamais de surveillance** dans la session principale : pas de `sleep`, `tail` ou `status` répétés, ni de comptage des résultats d'un banc en cours : le rapport de `pile attendre` suffit.
- **Lire le code** : pour concevoir, demander une carte à `code-explorer` avec des questions précises (fichiers, fonctions, numéros de ligne, ce qui appelle quoi). La tête ne lit elle-même que des passages ciblés : `grep -n` pour trouver l'endroit, puis 200 lignes au plus. Le hook `.claude/hooks/lecture_ciblee.py` refuse, dans la session principale, toute lecture de plus de 200 lignes d'un fichier de code (un gros fichier lu en entier fait compacter, puis relire).
- **Produire et vérifier, c'est pour les agents** : prototypes, maquettes, scripts d'images et captures vont à `generaliste` (pile) ; la relecture des captures et des images à `verif-visuel`. La tête décide du rendu et lit le rapport.
- **1 commande à sortie courte** : la faire soi-même. Un agent coûte ~15k tokens de démarrage.
- **Recherche web** : `.claude/.venv/bin/python .claude/gemini-tools/web_research.py "<mots-clés anglais>"` (skill `gemini-research`), ou l'agent `web-researcher`.
- **Gros fichiers** (journaux, transcriptions) : ne pas les lire ; `gemini_summarize.py` ou l'agent `summarizer`.
- **Travail mécanique** : workers OpenCode gratuits, `.claude/opencode-tools/ow [--rw] "<consigne>"` (skill `opencode-worker`). Relire le diff de tout `--rw`.
- **Toujours** un `subagent_type` du projet : les agents intégrés qui tournent sur Opus sont bloqués dans `.claude/settings.json` ; utiliser `code-explorer`, `planificateur`, `generaliste`.
- **Suivi de la conso** : barre d'état, relevé `.claude/conso/releve.jsonl`, bilan `python3 -I .claude/conso/bilan.py --version vX.Y`.
- **Quota atteint** : lancée par `.claude/lancer.sh` (tmux), la session reçoit un message de reprise à l'heure annoncée ; la pile reprend ses agents seule.
- **Confidentialité** : aucun secret ni aucune donnée personnelle (`.claude/fichiers-interdits.txt`) vers Gemini ou OpenCode.
