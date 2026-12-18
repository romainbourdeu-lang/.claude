---
name: opencode-worker
description: "Confier des tâches simples (lecture, résumé, recherche dans le code, boilerplate, petit test, modification mécanique bien cadrée) aux workers OpenCode gratuits via « ow », avec cascade de secours et sécurités."
allowed-tools: Bash(.claude/opencode-tools/ow *), Bash(git diff *), Bash(git status *)
---

# Workers OpenCode gratuits

## Quand
- Oui : trouver/compter/lister dans le code, résumer un fichier, écrire un test unitaire simple d'après un modèle existant, boilerplate, renommage mécanique, traduction de libellés.
- Non : conception, débogage subtil, règles de typage ou génération de code du compilateur, tout ce qui demande de lire le polycopié pour décider.
- Bons candidats ici : un `.deca` de test calqué sur un voisin (avec son en-tête), `toString`/`decompile` d'un nœud de `tree/` sur le modèle d'un nœud frère, une entrée de glossaire LaTeX, compter les « A FAIRE ».

## Comment
```
.claude/opencode-tools/ow [--rw] [--role capable|rapide] [--model NOM] [-f FICHIER] "consigne"
```
- Par défaut **lecture seule** (`ro-*`). `--rw` pour modifier (un seul `--rw` à la fois, verrou).
- `--role rapide` pour la lecture et le résumé, `capable` (défaut) pour le code.
- Cascade : si un modèle est saturé ou en échec, `ow` passe au suivant (4 essais max).
- Modèles et rôles : `.claude/opencode-tools/models.json` ; classement : `.claude/opencode-tools/bench-resultats.md`.

## Consigne
Autonome et fermée : fichiers exacts, ce qu'il faut produire, critère de réussite, format de réponse court. Exemple :
`ow --rw "Dans projet/src/main/java/fr/ensimag/deca/tree/Minus.java, écris decompile sur le modèle de Plus.java (même dossier). Lance mvn -q -B -o -f projet/pom.xml compile. Ne touche à aucun autre fichier."`

## Vérifier (obligatoire après --rw)
1. `ow` liste les fichiers touchés : lis leur `git diff`.
2. Lance le test ciblé toi-même.
3. Faux ou hors périmètre → `git checkout -- <ces fichiers seulement>` puis un autre essai (`--model`) ou reprise par un agent Claude.

## Sécurités en place (opencode.json, généré par gen_config.py)
Pas d'accès hors du dépôt, ni web, ni sous-agents. Commandes : lecture seule (+ en `rw` : `projet/test-deca.sh MOT` sans `-- OPT`, `mvn -q -B -o -f projet/pom.xml compile|test` sous cette forme exacte, une classe JUnit par `.claude/opencode-tools/mvn-test-classe.sh Classe`, lanceurs `test_*`, vitest/tsc). Redirections, `;`, `&&`, `xargs`, `find -delete/-exec` refusés. Fichiers protégés en écriture : `.claude/`, `.git/`, `CLAUDE.md`, `AGENTS.md`, `opencode.json`, plus `.claude/fichiers-proteges.txt` (ici : `pom.xml`, scripts et tests `provided/` des enseignants, `.gitlab-ci.yml`, `sources/`, `transcriptions/`, `resumes/commun/`, `Makefile`). Jamais de commit.
**Confidentialité** : modèles gratuits = données possiblement conservées. Jamais de secrets ni de données personnelles dans une consigne ; `ow -f` refuse les fichiers listés dans `.claude/fichiers-interdits.txt` et les secrets courants.

## Maintenance
Liste des modèles gratuits : `opencode models`. Après modification de `models.json` : `python3 -I .claude/opencode-tools/gen_config.py`. Nouveau classement : `python3 -I .claude/opencode-tools/bench.py` (≈15 min, à lancer détaché).
