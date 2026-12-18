# <Équipe> : compilateur Deca (Projet GL, Ensimag 2A)

Modèle de `CLAUDE.md` pour un dépôt du compilateur Deca (ou section à coller dans un `CLAUDE.md`
existant). Remplacer les `<…>`. Si le compilateur est un sous-module, préfixer les chemins par son
dossier et faire le git avec `git -C <dossier>`.

## Règles du projet
- Réponses, commentaires et messages en français correct, avec accents.
- Commits au format de l'équipe `<sujet : description>`, auteur = l'utilisateur, **jamais** de
  `Co-Authored-By` ni de mention de Claude ; **jamais de `git push`** sans demande explicite (branche
  partagée). Hooks : `garde_git.py` et `.claude/hooks/installer_hooks_git.sh`.
- Fichiers des enseignants **non modifiés** : `pom.xml` (sauf décision d'équipe), `src/test/script/`,
  tests `src/test/deca/**/provided/`, `src/main/bin/`. Le polycopié fait foi pour tout comportement.
- Charte contre la fraude (poly [Fraude]) : pas de code repris d'une autre équipe ou d'une année précédente.

## Commandes
| But | Commande |
|---|---|
| Compiler (ANTLR compris) | `mvn -q -B compile` ; tests compilés : `mvn -q -B test-compile` |
| Tests JUnit | `mvn -q -B test` ; une classe : `-Dtest=Classe` |
| Tests Deca | `./test-deca.sh [mots]` (filtre OU sur le chemin ; `-- -k "a and b"` pour un ET) |
| Un fichier | `src/test/script/launchers/test_synt F.deca`, `test_context F.deca`, `src/main/bin/decac F.deca && ima F.ass` |
| Polycopié | `python3 -I .claude/deca/poly.py chapitres | chercher MOT | page N [M]` (`POLY_PDF=<chemin du PDF>`) |

## Façon de travailler
- Skills : **`deca-projet`** (carte du squelette, étapes, pages du poly) et **`deca-tests`**
  (oracle, rangement et en-têtes des tests, JUnit, CI). Les charger avant toute exploration.
  Aussi : `git-equipe`, `tuteur-deca` (expliquer sans coder à la place), `planning-gl`.
- Une étape = un plan (`planificateur`, validé par l'utilisateur) → tests d'abord
  (`auteur-tests-deca`) → `chef-de-chantier` par plages de 4 tâches (implementer → reviewer) →
  `test-runner`. Guide d'étape pour l'équipe : `redacteur-guide`.
- La session principale ne lit pas la sortie complète des tests ni le polycopié entier.
- **Toujours** un `subagent_type` du projet (`code-explorer`, `planificateur`, `generaliste`…) ;
  les agents intégrés sur Opus sont bloqués.
