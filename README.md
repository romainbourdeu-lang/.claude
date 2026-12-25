# Boîte à outils Claude Code : « la tête et les mains »

Agents, skills et scripts pour mener un gros projet avec [Claude Code](https://claude.com/claude-code) en consommant le moins possible de quota.

L'idée : la session principale (Opus, « la tête ») conçoit, décide et vérifie. Tout le reste part vers les « mains » :
- des agents Sonnet ou Haiku ;
- des workers OpenCode gratuits ;
- Gemini, pour la recherche web et les gros fichiers.

La tête ne surveille jamais rien elle-même. Elle pose des travaux dans une **pile**, puis elle est réveillée quand ils sont finis.

**Branche `interface-perso`** : la version de la boîte à outils adaptée au tableau de bord personnel interface-perso (Django, React, Docker). La branche `main` vient du projet Conv'IA. Une correction utile à tous se fait sur `main`, puis se fusionne ici.

## Ce qu'il y a dedans

| Dossier | Rôle |
|---|---|
| `agents/` | Agents du projet, avec un modèle et un effort fixés (Haiku pour la lecture, Sonnet pour le code). `chef-de-chantier` exécute une plage de tâches d'un plan : implementer, relecture, corrections, journal et commits. |
| `skills/` | Savoir-faire chargés à la demande. `routage` dit quelle tâche va à quel outil. |
| `pile/` | File de travaux en arrière-plan : agents (`claude -p`), workers OpenCode, commandes. Elle gère les verrous GPU et écriture, les dépendances, la reprise après quota et la pause. |
| `opencode-tools/` | `ow` : confie une tâche à un worker OpenCode gratuit, avec une cascade de modèles. `gen_config.py` génère `opencode.json` avec des permissions strictes. |
| `gemini-tools/` | Recherche web sourcée et résumé de gros fichiers, avec une clé API Gemini. |
| `conso/` | Barre d'état (quota 5 h et semaine, contexte, pile) et bilan de consommation par version. |
| `hooks/` | Reprise automatique de la session quand le quota revient (sessions lancées dans tmux) ; protection des données personnelles (`acces_bloques.py`) ; règles du projet sur `git push` et PCD (`garde_interface.py`, testé par `test_garde_interface.py`). |
| `audit/` | Audit d'une session : qui a consommé quoi. |
| `modeles/` | Modèles de `CLAUDE.md` et `AGENTS.md` pour un nouveau projet. |

## Installation

Prérequis :
- Linux ou WSL, Python 3.10 ou plus, git, Claude Code ;
- conseillés : tmux, [OpenCode](https://opencode.ai), une clé [Gemini](https://aistudio.google.com/apikey) gratuite, rtk.

Ici, `.claude` est un **sous-module** du projet : le projet retient la version exacte des outils. Ne pas l'ajouter à `.gitignore`.

```sh
git clone --recurse-submodules <adresse du projet>
cd interface-perso
.claude/installer.sh
```

Pour modifier la boîte à outils : `git -C .claude switch interface-perso`, commiter et pousser là, puis commiter la nouvelle version du sous-module dans le projet.

L'installateur :
- vérifie les outils ;
- crée `.claude/.venv` ;
- copie les réglages du projet (`outils/claude/*.txt`), ou à défaut les exemples ;
- installe le hook git `pre-push` et les dépendances des captures ;
- crée `CLAUDE.md` et `AGENTS.md` s'ils manquent ;
- génère `opencode.json` ;
- te dit comment poser la clé Gemini.

Il n'écrase rien et peut être relancé.

Ensuite (déjà fait pour interface-perso ; les trois listes ont leur référence dans `outils/claude/`) :
1. Complète `CLAUDE.md` (règles et commandes de ton projet) et `AGENTS.md` (consignes des workers OpenCode).
2. Adapte `fichiers-interdits.txt` : les fichiers qui ne doivent jamais partir vers Gemini ou OpenCode.
3. Adapte `fichiers-proteges.txt` : les fichiers qu'un worker ne doit jamais modifier. Relance ensuite `python3 -I .claude/opencode-tools/gen_config.py`.
4. Adapte `acces-bloques.txt` : les données personnelles auxquelles Claude ne touche jamais sans ton accord (voir « Sécurité et limites »).
5. Lance Claude avec `.claude/lancer.sh` (dans tmux, pour la reprise après quota) ou simplement `claude`.

## Utilisation courante

```sh
.claude/pile/pile ajouter --agent chef-de-chantier --nom taches-1-4 "Exécute les tâches 1 à 4 du plan docs/plans/…"
.claude/pile/pile ajouter --cmd --nom tests "outils/claude/essai.sh tests"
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

## Propre à interface-perso

- agents `relecteur-securite` (connexion, accès, mails, secrets) et `verif-pcd` (état du serveur, lecture seule) ;
- skills `interface-projet` (carte du code), `interface-tests`, `captures`, `livraison`, `pcd` ;
- hook `garde_interface.py` : pas de push forcé, direct sur `main` ou depuis la pile ; confirmation avant une commande dangereuse sur PCD.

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
