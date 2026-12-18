---
name: routage
description: "Table détaillée « quelle tâche → quel outil ou agent » pour économiser les tokens dans le projet (Gemini, workers OpenCode gratuits, agents Haiku/Sonnet). À charger avant de lancer un agent ou une série de délégations, et quand un skill (superpowers…) demande un sous-agent."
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
| Résumer transcriptions, journaux, longues docs | agent `summarizer` ou `gemini_summarize.py` direct | Gemini flash-lite / gratuit |
| Boilerplate, test simple, renommage mécanique | agent `opencode-dispatcher` (ou `ow --rw` + relecture du diff) | gratuit + Haiku |
| Lancer les tests (mvn, test-deca.sh) et lire les échecs | agent `test-runner` | Haiku low |
| Commande longue (make all, transcription, suite complète) | pile `--cmd` (`--gpu` pour Whisper) | — |
| Journal, état du projet, doc mécanique | agent `doc-writer` | Haiku low |
| Exécuter une plage de tâches d'un plan validé | agent `chef-de-chantier` (ou via la pile) | Sonnet medium |
| Une seule tâche isolée (TDD + commit) | agent `implementer` | Sonnet medium |
| Travaux longs, parallèles ou GPU (transcription, compilation de tout, agents de fond) | `.claude/pile/pile ajouter …` puis un `pile attendre` en arrière-plan | selon le travail |
| Relecture d'une tâche | agent `reviewer` (une seule passe) | Sonnet medium |
| Bug difficile, test qui échoue sans raison claire | agent `debugger` | Sonnet medium |
| Esquisse de plan | agent `planificateur` | Sonnet medium |
| Relecture finale d'une version | agent `architect-reviewer` | Sonnet high |
| Tâche à étapes sans agent dédié | agent `generaliste` | Sonnet medium |
| Relire des captures, images ou pages de PDF rendues | agent `verif-visuel` | Haiku low |
| Conception, spec, arbitrage, décision | session principale | Opus |

### Compilateur Deca (sous-module `projet/`, skills `deca-projet`, `deca-tests`)
| Tâche | Où | Modèle |
|---|---|---|
| Où est codé X, que reste-t-il à faire (« A FAIRE ») | `rtk grep -rn` direct, ou `code-explorer` pour une carte | — / Haiku low |
| Ce que dit le polycopié sur X | `python3 -I .claude/deca/poly.py chercher X` puis `page N` (sortie courte) | — |
| État de la base de tests (couverture, en-têtes, doublons) | `python3 -I .claude/deca/audit_tests.py [--regles]` (sortie courte, rien n'est lancé) | — |
| Plan d'une étape ou d'une fonctionnalité | `planificateur` (lit le poly et le squelette) puis validation par l'utilisateur | Sonnet medium |
| Écrire une série de tests `.deca` règle par règle | agent `auteur-tests-deca` (pile) | Sonnet medium |
| Implémenter une tâche (TDD + commit dans `projet/`) | `implementer` ; une plage : `chef-de-chantier` | Sonnet medium |
| Nœud de `tree/` calqué sur un nœud frère, `.deca` calqué sur un voisin | `opencode-dispatcher` | gratuit + Haiku |
| Lancer les tests, résumer les échecs par étape | `test-runner` | Haiku low |
| Guide de l'étape dans `aide/` (LaTeX) | agent `redacteur-guide` (pile), consigne `.claude/deca/consigne-guide.md` | Sonnet medium |
| Pipeline CI GitLab, `ci/` | session principale pour décider (voir décision du 18/12 dans `deca-tests`), `implementer` pour coder | Opus / Sonnet |
| Expliquer, guider pas à pas sans coder à la place de l'utilisateur | session principale + skill `tuteur-deca` | Opus |
| Opération git (merge, conflit, sous-module, branches de l'équipe) | session principale + skill `git-equipe` ; commandes courtes en direct | Opus |
| Modifier le planning, préparer un suivi | skill `planning-gl` ; rapport d'activité ou slides : `generaliste` avec les chiffres fournis | — / Sonnet medium |

Rien n'est poussé automatiquement : la branche du sous-module est partagée par l'équipe. Les hooks
`garde_git.py` (Claude Code) et `commit-msg` (git) refusent tout commit avec `Co-Authored-By` ou une
mention de Claude, et `git push` demande confirmation (refusé dans la pile).

### Projets de résumés de cours (skills `ingestion-cours`, `resume-latex`)
| Tâche | Où | Modèle |
|---|---|---|
| Inventaire des supports, découpage en thèmes, questions à l'utilisateur | session principale | Opus |
| Télécharger vidéos, transcrire (Whisper) | pile `--cmd` (`--gpu` pour la transcription) | — |
| Extraire le texte des PDF | `outils/nettoyer_diapos.py`, `pdftotext` en direct (sortie redirigée vers `travail/`) | — |
| Écrire un résumé de thème ou la synthèse | agent `redacteur-resume` dans la pile, un travail par thème | Sonnet medium |
| Vérifier le fond d'un résumé par rapport aux sources | agent `relecteur-fond` (`--apres` le rédacteur ; lecture seule, parallèle) | Sonnet medium |
| Horodatages `\vt{}` cohérents avec la transcription | `python3 -I outils/verifier_vt.py resumes/NN-x/NN-x.tex` en direct | — |
| Poser toute la chaîne d'un thème (rédaction → fond → corrections → visuel) | `outils/poser_theme.sh NN …` | — |
| Compiler, lire les journaux, corriger le mécanique | `python3 -I outils/verifier_latex.py` en direct (sortie courte), ou agent `verif-latex` s'il y a des corrections | — / Haiku low |
| Regarder les pages rendues | agent `verif-visuel` sur les PNG de `verifier_latex.py --apercu`, en priorité les pages données par `--pages-figures` | Haiku low |
| Question précise sur une transcription ou le polycopié | `rtk grep -n` ciblé, ou agent `summarizer` | — / Gemini |

La session principale ne lit **jamais** diapos, transcriptions ou polycopié en entier ; elle ne
charge pas non plus les PNG des pages. Enchaînement type par thème :
`pile ajouter --agent redacteur-resume --nom res-03 "…"` (p010), puis
`pile ajouter --agent relecteur-fond --apres p010 --nom fond-03 "…"`, puis un `pile attendre`.
Le premier résumé se fait seul et se fait valider par l'utilisateur avant de lancer les autres.

## La pile (`.claude/pile/pile`)
- `ajouter --agent NOM "consigne"` : agent du projet lancé en fond par `claude -p` (modèle et effort du fichier de l'agent ; Opus refusé). `--ow [--rw] [--role rapide]` : worker gratuit. `--cmd "commande"` : shell.
- `--gpu` : un seul travail GPU à la fois. Écriture dans le dépôt sérialisée d'office (`--rw`, implementer, debugger, doc-writer, generaliste, chef-de-chantier, redacteur-resume, verif-latex, redacteur-guide, auteur-tests-deca ; `--ecrit` pour forcer). `--apres p003,p004` : dépendances (si l'une échoue, le travail n'est pas lancé). `--delai S` : 2 h par défaut, 8 h pour `--cmd`.
- Puis **un seul** `pile attendre [IDs]` avec `run_in_background: true` : réveil à la fin, un rapport de 40 lignes au plus par travail (agent : son rapport final ; `--cmd` : 30 dernières lignes).
- `pile etat` (avec le coût de chaque travail et le total), `pile rapport ID [--complet]`, `pile annuler ID`. Dossiers : `.claude/pile/travaux/<id>/` ; coûts dans `.claude/pile/conso.jsonl`.
- `pile pause` / `pile reprendre` ; `pile pause --quota N` : plus rien ne démarre dès que le quota de la semaine atteint N % (relevé de la barre d'état) ; `--quota off` retire le seuil. Ne jamais écrire de script de surveillance à la place.
- Quota atteint : l'agent passe en état `quota`, attend l'heure de reprise (+ 2 min) et repart dans la même conversation (`--resume`), 6 fois au plus.
- Un agent lancé par la pile ne peut pas poser de question : la consigne doit être complète (fichiers, critères, ce qu'il faut rendre).
- Dans une consigne, désigner les données protégées (`acces-bloques.txt`) sans écrire leur chemin, par exemple « la base de l'utilisateur (voir CLAUDE.md) » : un chemin écrit en clair fait demander une confirmation.
- Chef de chantier : **4 tâches au plus** par plage. Une commande longue (pipeline CI, `codegen/perf`, `make all`) est toujours un travail à part, jamais dans la plage d'un chef (sinon il attend dans sa session et dépasse son délai).
- Exemple : `pile ajouter --agent auteur-tests-deca --nom tests-B "Étape B, règles 3.17 à 3.33…"` (p030), puis `pile ajouter --agent chef-de-chantier --apres p030 "Plan docs/superpowers/plans/…md, tâches 1 à 4"` (p031), puis `pile ajouter --agent test-runner --apres p031 "./test-deca.sh context"`, puis `pile attendre` en arrière-plan.

## Règles
- **La tête n'exécute pas, ne surveille pas, ne tient pas de registre** : elle pose des travaux (chef-de-chantier, pile), attend une fois, lit des rapports courts, décide.
- **Toujours** un `subagent_type` du projet. `Explore`, `Plan`, `general-purpose`, `claude`, `fork` et `code-simplifier` sont bloqués (ils tournent sur Opus) : utiliser `code-explorer`, `planificateur`, `generaliste`. Jamais `model: opus`, jamais d’`effort` supérieur à celui de l’agent.
- **Superpowers** (`subagent-driven-development`, `requesting-code-review`, `dispatching-parallel-agents`) : l'« implementer » = agent `implementer` ; les deux relecteurs par tâche (spec + qualité) = **un seul** agent `reviewer` ; le relecteur final = `architect-reviewer`. Les tâches purement mécaniques d'un plan peuvent aller à `opencode-dispatcher`.
- Paralléliser les agents en lecture seule ; jamais deux agents qui écrivent les mêmes fichiers (un seul `ow --rw` à la fois, verrou intégré).
- Demander à chaque agent un rapport court et chiffré ; ne pas relire derrière lui ce qu'il a déjà vérifié, sauf diff d'un worker gratuit.
- Gros contenus (transcriptions, polycopié, sortie complète de test-deca.sh, `.log` LaTeX) : jamais lus en entier dans la session principale. Le hook `discipline_tete.py` le rappelle (avertissement, pas de blocage).
- **Hook RTK et mode auto** : en mode auto, une réécriture par le hook RTK annule la vérification et fait refuser la commande (rtk-ai/rtk#4627, pas corrigé en 1.4.0). Parade, hors de ce dépôt : `~/.claude/hooks/rtk-sauf-auto.sh` (branché dans `~/.claude/settings.json` à la place de `rtk hook claude`) ne réécrit rien en mode auto, et `~/.claude/RTK.md` demande de préfixer soi-même par `rtk`. Sur une machine sans cette parade, si un appel est refusé avec « a hook changed this call's input », relancer **une fois** exactement la commande citée (vérifier le dossier courant), puis ne plus insister.
- `agy` (Antigravity) : **ne pas utiliser** (quota trop faible). WebSearch/WebFetch : seulement si le script Gemini échoue.
- Confidentialité : aucun secret ni aucune donnée personnelle (`.claude/fichiers-interdits.txt`) vers Gemini ou OpenCode.
