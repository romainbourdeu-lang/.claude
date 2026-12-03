---
name: livraison
description: "Sortir une nouvelle version de Conv'IA : vérifications finales, numéro de version dans les 4 fichiers, état du projet, installateur Windows construit en tâche de fond, envoi sur GitHub. À utiliser à la fin de l'exécution d'un plan validé."
---

# Livrer une version

## Avant
1. Toutes les tâches du plan sont `complete` dans le journal (skill `journal-de-plan`).
2. Relecture finale faite par l'agent `architect-reviewer` ; corrections faites (`Final: fixed`) ou reportées (`Final: minor (deferred)`).
3. Vérifications (agent `test-runner`) : `rtk vitest run`, `rtk tsc -b`, Rust `cd src-tauri/core && rtk cargo test`, compilation Windows `cd src-tauri && cargo xwin check --target x86_64-pc-windows-msvc` (avec `export PATH=$HOME/.cargo/bin:$PATH`).
4. Banc fait si le comportement du LLM a changé (skill `essai-conversation`), captures si l'interface a changé (skill `captures`).

## Version
- Numéro `0.X.Y` dans **les 4 fichiers** : `package.json`, `src-tauri/tauri.conf.json`, `src-tauri/Cargo.toml`, `src-tauri/core/Cargo.toml` (le `Cargo.lock` suit au prochain build).
- `docs/etat-du-projet.md` : date en tête, « En bref » (version, nb de tests), ligne du tableau « Versions » (date, contenu, documents), points ouverts, défauts mineurs reportés de la version, décisions de l'utilisateur prises pendant la version.
- Commit `docs(vX.Y): … ; version 0.X.Y`, puis `rtk git push`.

## Installateur
```bash
nohup setsid scripts/build-windows.sh > <scratchpad>/build.log 2>&1 < /dev/null &
```
- Long (plusieurs dizaines de minutes) : suivre le journal et dire à l'utilisateur où en est le build.
- Résultat : `dist-installer/ConvIA_<version>_x64-setup.exe` (~680 Mo, non versionné). Vérifier sa taille par rapport à `src-tauri/target/x86_64-pc-windows-msvc/release/bundle/nsis/`.
- Après un plantage de WSL pendant le build : `git fsck` (des objets vides sont déjà apparus).

## Annoncer à l'utilisateur
En français simple : ce qui change pour lui dans l'appli, ce qu'il doit tester en priorité, les choix faits sans lui (`Ruling`), les défauts connus, le chemin de l'installateur.

Ajouter 3 lignes de conso, tirées de `python3 -I .claude/conso/bilan.py --version vX.Y --version <précédente>` : quota de la semaine consommé, part tête / agents / pile, et le plus gros poste s'il est anormal (comparé à la version précédente).
