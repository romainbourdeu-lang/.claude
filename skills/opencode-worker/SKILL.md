---
name: opencode-worker
description: "Confier des tâches simples (lecture, résumé, recherche dans le code, boilerplate, petit test, modification mécanique bien cadrée) aux workers OpenCode gratuits via « ow », avec cascade de secours et sécurités."
allowed-tools: Bash(.claude/opencode-tools/ow *), Bash(git diff *), Bash(git status *)
---

# Workers OpenCode gratuits

## Quand
- Oui : trouver/compter/lister dans le code, résumer un fichier, écrire un test unitaire simple d'après un modèle existant, boilerplate, renommage mécanique, traduction de libellés.
- Non : conception, débogage subtil, connexion et accès, mails, migrations, `pcd/`, visuel.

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
`ow --rw "Dans serveur/modules/taches/tests.py, ajoute un test 'titre vide refusé' sur le modèle du test voisin. Ne lance pas les tests. Ne touche à aucun autre fichier."`

## Vérifier (obligatoire après --rw)
1. `ow` liste les fichiers touchés : lis leur `git diff`.
2. Lance le test ciblé toi-même : un worker n'a pas Docker, donc aucun test du serveur.
3. Faux ou hors périmètre → `git checkout -- <ces fichiers seulement>` puis un autre essai (`--model`) ou reprise par un agent Claude.

## Sécurités en place (opencode.json, généré par gen_config.py)
Pas d'accès hors du dépôt, ni web, ni sous-agents. Commandes : lecture seule, même en `rw` : un worker qui lance les tests exécuterait le code qu'il vient d'écrire. Relire le diff **avant** de lancer tests ou compilation. Jamais Docker. Redirections, `;`, `&&`, `xargs`, `find -delete/-exec` refusés. Fichiers protégés en écriture : `.claude/`, `.git/`, `CLAUDE.md`, `AGENTS.md`, `opencode.json`, et la liste d'`outils/claude/fichiers-proteges.txt`. Jamais de commit.
**Confidentialité** : modèles gratuits = données possiblement conservées. Jamais de secrets ni de données personnelles dans une consigne ; `ow -f` refuse les fichiers listés dans `.claude/fichiers-interdits.txt` et les secrets courants.

## Maintenance
Liste des modèles gratuits : `opencode models`. Après modification de `models.json` : `python3 -I .claude/opencode-tools/gen_config.py`. Nouveau classement : `python3 -I .claude/opencode-tools/bench.py` (≈15 min, à lancer détaché).
