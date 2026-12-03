---
name: journal-de-plan
description: "Formats Conv'IA pour le journal d'exécution d'un plan, la mise à jour de docs/etat-du-projet.md, les messages de commit et le numéro de version."
---

# Journal, état du projet, commits

## Journal (`docs/superpowers/plans/AAAA-MM-JJ-conv-ia-vX-Y-sujet-journal.md`)
Une ligne par événement, en français, dense :
```
# SDD ledger — plan: docs/superpowers/plans/<plan>.md
Spec : <où est la spec / décisions validées>
Pre-flight: <dépendances entre tâches>
Task N: complete — <ce qui a été fait, chiffres (nb de tests)>
Ruling: <choix fait sans l'utilisateur> — coût si faux : <conséquence>
Final: fixed — <problème trouvé à la relecture finale et corrigé>
Final: minor (deferred): <défaut mineur reporté>
```
Les `Ruling:` peuvent être en ligne dans un `Task N:`.

## `docs/etat-du-projet.md`
À chaque version : « En bref » (version, date, nb de tests), ligne du tableau « Versions », décisions durables de l'utilisateur, points ouverts, défauts mineurs reportés (section de la version). Date du jour en tête.

## Commits
- Français, `type(vX.Y): description` avec `type` ∈ `feat`, `fix`, `perf`, `test`, `docs`.
- Branche `feat/v1`, puis `rtk git push`. Un commit par tâche pendant un plan.

## Numéro de version
`package.json`, `src-tauri/tauri.conf.json`, `src-tauri/Cargo.toml`, `src-tauri/core/Cargo.toml` (le `Cargo.lock` suit).
