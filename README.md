# Boîte à outils Claude Code : « la tête et les mains »

Agents, skills et scripts pour mener un gros projet avec [Claude Code](https://claude.com/claude-code) en consommant le moins possible de quota.

L'idée : la session principale (Opus, « la tête ») conçoit, décide et vérifie. Tout le reste part vers les « mains » :
- des agents Sonnet ou Haiku ;
- des workers OpenCode gratuits ;
- Gemini, pour la recherche web et les gros fichiers.

La tête ne surveille jamais rien elle-même. Elle pose des travaux dans une **pile**, puis elle est réveillée quand ils sont finis.

Né du projet Conv'IA, adapté ici au Projet GL (branche `projet-GL`, voir plus bas).

## Ce qu'il y a dedans

| Dossier | Rôle |
|---|---|
| `agents/` | Agents du projet, avec un modèle et un effort fixés (Haiku pour la lecture, Sonnet pour le code). `chef-de-chantier` exécute une plage de tâches d'un plan : implementer, relecture, corrections, journal et commits. |
| `skills/` | Savoir-faire chargés à la demande. `routage` dit quelle tâche va à quel outil. |
| `pile/` | File de travaux en arrière-plan : agents (`claude -p`), workers OpenCode, commandes. Elle gère les verrous GPU et écriture, les dépendances, la reprise après quota et la pause. |
| `opencode-tools/` | `ow` : confie une tâche à un worker OpenCode gratuit, avec une cascade de modèles. `gen_config.py` génère `opencode.json` avec des permissions strictes. |
| `gemini-tools/` | Recherche web sourcée et résumé de gros fichiers, avec une clé API Gemini. |
| `conso/` | Barre d'état (quota 5 h et semaine, contexte, pile) et bilan de consommation par version. |
| `hooks/` | Reprise automatique de la session quand le quota revient (sessions lancées dans tmux) ; protection des données personnelles (`acces_bloques.py`). |
| `audit/` | Audit d'une session : qui a consommé quoi. |
| `modeles/` | Modèles de `CLAUDE.md` et `AGENTS.md` pour un nouveau projet. |

## Installation

Prérequis :
- Linux ou WSL, Python 3.10 ou plus, git, Claude Code ;
- conseillés : tmux, [OpenCode](https://opencode.ai), une clé [Gemini](https://aistudio.google.com/apikey) gratuite, rtk.

```sh
cd mon-projet
git clone https://github.com/romainbourdeu-lang/.claude.git .claude
echo ".claude/" >> .gitignore      # le dossier a son propre dépôt
.claude/installer.sh               # ou : .claude/installer.sh --sans-exemples
```

L'installateur :
- vérifie les outils ;
- crée `.claude/.venv` ;
- copie les réglages d'exemple ;
- crée `CLAUDE.md` et `AGENTS.md` s'ils manquent ;
- génère `opencode.json` ;
- te dit comment poser la clé Gemini.

Il n'écrase rien et peut être relancé.

Ensuite :
1. Complète `CLAUDE.md` (règles et commandes de ton projet) et `AGENTS.md` (consignes des workers OpenCode).
2. Adapte `.claude/fichiers-interdits.txt` : les fichiers qui ne doivent jamais partir vers Gemini ou OpenCode.
3. Adapte `.claude/fichiers-proteges.txt` : les fichiers qu'un worker ne doit jamais modifier. Relance ensuite `python3 -I .claude/opencode-tools/gen_config.py`.
4. Adapte `.claude/acces-bloques.txt` : les données personnelles auxquelles Claude ne touche jamais sans ton accord (voir « Sécurité et limites »).
5. Lance Claude avec `.claude/lancer.sh` (dans tmux, pour la reprise après quota) ou simplement `claude`.

## Utilisation courante

```sh
.claude/pile/pile ajouter --agent chef-de-chantier --nom taches-1-4 "Exécute les tâches 1 à 4 du plan docs/plans/…"
.claude/pile/pile ajouter --cmd --nom tests "cd projet && ./test-deca.sh"
.claude/pile/pile attendre          # en arrière-plan dans Claude : réveil à la fin
.claude/pile/pile etat              # une ligne par travail, avec le coût
.claude/pile/pile pause             # plus rien ne démarre ; « pile reprendre » pour repartir
.claude/pile/pile pause --quota 70  # pause automatique à 70 % du quota de la semaine
.claude/opencode-tools/ow "Liste les fonctions exportées de src/x.ts"
.claude/opencode-tools/ow --rw "Renomme foo en bar dans src/y.ts"   # relis le diff ensuite
.claude/.venv/bin/python .claude/gemini-tools/web_research.py "vite 6 breaking changes"
python3 -I .claude/conso/bilan.py --version v1.2
```

En pratique, tu n'as pas à taper tout ça : `CLAUDE.md` et le skill `routage` disent à Claude quand utiliser chaque outil.

## Branche `cours-latex` : résumés de cours en LaTeX

Variante pour un projet qui transforme les supports d'un cours (diapos, polycopié, vidéos, site)
en résumés de révision LaTeX → PDF. Née du Projet GL (Ensimag 2A). Les exemples Conv'IA y sont retirés.

```sh
git clone -b cours-latex https://github.com/romainbourdeu-lang/.claude.git .claude
.claude/installer.sh               # CLAUDE.md et AGENTS.md viennent de modeles/ (version « cours »)
.claude/cours/installer-cours.sh   # dossiers, outils/, modèle LaTeX, outils/.venv (Whisper)
```

| Élément | Rôle |
|---|---|
| skill `ingestion-cours` | téléchargement (Pod, site), texte des PDF, transcription Whisper dans la pile |
| skill `resume-latex` | méthode diapos + vidéo, conventions du style, pièges LaTeX, vérifications, rapport |
| agent `redacteur-resume` (Sonnet) | écrit un résumé de thème, lit lui-même les grosses sources, compile jusqu'à OK |
| agent `relecteur-fond` (Sonnet) | compare un résumé à ses sources : oublis, contresens, non sourcé |
| agent `verif-latex` (Haiku) | compile et corrige le mécanique (clés, références, débordements) |
| `cours/outils/verifier_latex.py` | compile et ne rend que ce qui est à corriger ; `--apercu` rend les pages en PNG |
| `cours/outils/` | `transcrire.py` (faster-whisper, GPU sinon CPU), `nettoyer_diapos.py`, `telecharger_pod.sh`, `site_vers_markdown.py`, `verifier_gls.py` |
| `cours/modele/` | `commun/cours.sty` (encadrés, glossaire, listings, page de titre), `renvois.sty`, `latexmkrc`, `Makefile` (`make all` → `pdf/`, build dans `build/`, `make NN-theme`, `make verifier`, `make clean`), résumé d'exemple, modèle de `consigne-resume.md` |

À adapter par cours : `\coursnom` et `\coursorigine` dans `cours.sty`, les blocs « PROPRE AU
COURS », `outils/consigne-resume.md`, `outils/vocabulaire.txt` (aide Whisper).

## Branche `projet-GL` : compilateur Deca + résumés de cours

Branche dérivée de `cours-latex` pour le Projet GL (Ensimag 2A). Le dépôt contient le compilateur
Deca de l'équipe (sous-module `projet/`, Java 21, Maven, ANTLR, JUnit 5) et les résumés de cours.
Les exemples Conv'IA (bancs, GPU/LLM, personnages, `journal-de-plan`) en sont retirés.

| Élément | Rôle |
|---|---|
| skill `deca-projet` | carte du squelette, étapes A/B/C, pages du poly, commandes, guides `aide/` |
| skill `deca-tests` | `test-deca.sh` et son oracle, rangement et en-têtes des `.deca`, JUnit, CI GitLab |
| `deca/poly.py` | `chapitres`, `chercher MOT`, `page N [M]` : le polycopié sans jamais le lire en entier |
| agent `test-runner` (réécrit) | mvn test-compile → mvn test → test-deca.sh ; ne rend que les échecs |
| agents `implementer`, `chef-de-chantier`, `debugger` | adaptés à Deca : TDD Java, `git -C projet`, jamais de push |
| agent `auteur-tests-deca` (Sonnet) | écrit des tests `.deca` règle par règle dans `unprovided/<Thème>/` |
| agent `redacteur-guide` (Sonnet) | écrit un guide `aide/NN-etape-X` (consigne `deca/consigne-guide.md`) |
| `cours/outils/verifier_vt.py` | contrôle les horodatages `\vt{}` contre les transcriptions |
| `cours/outils/poser_theme.sh` | pose la chaîne rédacteur → relecteur → corrections → visuel d'un thème |
| `verifier_latex.py --pages-figures` / `--index-max` | pages à figures à regarder ; plafond d'entrées d'index |
| hook `discipline_tete.py` | PostToolUse : avertit si la tête lit une source, une transcription, un `.log`, ou recompile/reteste en boucle |
| `modeles/CLAUDE-deca.md` | modèle de `CLAUDE.md` pour un dépôt Deca |
| skills `git-equipe`, `tuteur-deca`, `planning-gl` | git à trois dépôts et en équipe ; mode explication (aide-mémoire ANTLR) ; planning Planner et suivis |
| hook `garde_git.py` + `hooks/git/commit-msg` | refusent tout commit avec `Co-Authored-By` ou une mention de Claude ; `git push` demande confirmation (refusé dans la pile). `hooks/installer_hooks_git.sh` installe le hook git (appelé par `installer.sh`) |
| agent `reviewer` | liste de contrôle Deca : poly cité, `liste_erreurs.txt`, fichiers des enseignants, en-têtes, commits |

Agent retiré : `bench-runner`.

Les autres agents sont généraux. Ils lisent les règles du projet dans ton `CLAUDE.md`.

## Sécurité et limites

- **Workers gratuits et Gemini** : leurs fournisseurs peuvent conserver les données envoyées. N'y mets ni secret, ni donnée personnelle.
  - `ow -f` et `gemini_summarize.py` refusent les secrets courants et `fichiers-interdits.txt`.
  - Les workers OpenCode n'ont droit qu'à une liste fermée de commandes de lecture, sans `.env`, `.ssh` ni clés.
  - Ces garde-fous réduisent le risque sans le supprimer : un worker voit les fichiers du dépôt.
- **Données personnelles** : le hook `hooks/acces_bloques.py` surveille les commandes et les chemins de fichiers. Si l'un d'eux correspond à un motif de `acces-bloques.txt`, Claude Code te demande confirmation dans la session principale, et l'accès est refusé dans les travaux de la pile. Le hook repère les chemins écrits en clair, pas un chemin construit par morceaux dans un script. Une mention entre guillemets précédée de près par une négation (« jamais lire … ») est prise pour un interdit rappelé dans une consigne, et ignorée. Dans les consignes, mieux vaut désigner ces données sans écrire leur chemin.
- **`ow --rw`** modifie le dépôt : relis toujours le diff avant d'accepter.
- **La pile** lance `claude -p --permission-mode auto` : les agents agissent sans te demander confirmation, dans les limites de leurs outils et du mode auto.
- **Reprise après quota** : un processus attend la fin du quota, puis tape un message dans le panneau tmux de la session. Seulement si la session tourne dans tmux et qu'elle n'a pas déjà repris.
- **Coûts affichés** : ce sont des « équivalents API » (tarifs publics), utiles pour comparer les postes entre eux. Avec un abonnement, la vraie mesure est le pourcentage de quota de la barre d'état.
- Testé sous WSL 2 (Ubuntu). Les agents et skills sont rédigés en français.

## Licence

MIT, voir `LICENSE`.
