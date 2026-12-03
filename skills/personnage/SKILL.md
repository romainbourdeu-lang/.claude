---
name: personnage
description: "Créer ou modifier des personnages au format de Conv'IA (catalogue de champs, pack d'exemples, visage figé et graine, relations réciproques, âge, diversité des traits). À utiliser pour ajouter des personnages proposés, des personnages de test ou de banc."
---

# Personnages au format de l'appli

## Où
- **Catalogue des champs** : `src/domain/catalog/` (`physique.ts`, `caractere.ts`, `vie.ts`, `index.ts` : `CHARACTER_CATALOG`). Les champs sont des presets (`P(id, 'Nom du preset')`), curseurs (`S`), textes (`T`), étiquettes (`G`), couleurs (`C`). **Utiliser uniquement des presets et étiquettes qui existent** (une erreur est levée sinon).
- **Pack d'exemples** : `src/domain/examples/pack.ts` (constructeurs `P/S/T/G/C`, `make(id, nom, étapes, customs)`, ids `ex-…`, tableau `FACES` : visage figé + graine), installation `examples/install.ts`, tests `examples/pack.test.ts`.
- **Personnages de test** : `tests/llm/helpers.ts` (`character()`, `preset`, `slider`, `text`, `tags`).
- **Fiche → texte du prompt** : `src/domain/prompt/sheet.ts` (vérifier ce que le modèle voit vraiment avec l'outil du skill `prompt-llm`).

## Règles de l'utilisateur
- **Âge : 18 à 25 ans** pour les personnages proposés (c'est à peu près son âge).
- **Diversité réelle** hors âge : milieu, études ou métier, tempérament (Big Five), registre et façon d'écrire (orthographe, emojis, longueur, expressions), valeurs, défauts, passions, rapport aux autres. **Matrice des traits** (existants + nouveaux) dans le document de travail pour prouver l'absence de doublons ; deux personnages ne partagent pas plus de 2 traits saillants.
- **Visage figé** (anglais) au format des `FACES` existants : commence par « a N-year-old adult French woman/man named X », puis forme du visage, peau, yeux, sourcils, nez, bouche, cheveux, signe distinctif. `adult` et l'âge sont obligatoires (règle « jamais de mineur dans une image », `images/prompts.ts`). **Graine** unique (pas de collision avec les graines existantes).
- **Relations** : réciproques et asymétriques si utile (A → B ≠ B → A), en une phrase concrète ; elles créent des tensions et des envies, pas seulement « amis ».
- Textes en français naturel ; expressions (`expr`) propres à chaque personnage, sans tics partagés.

## Vérifier
1. `rtk vitest run src/domain/examples` (+ `rtk tsc -b`).
2. Voix distinctes : quelques personnages dans un essai court (skill `essai-conversation`, niveau 1), noté par `juge-conversation` (critère « Voix distinctes »).
3. Portraits : skill `images-zimage` (visage figé + graine), seulement si l'utilisateur le demande ou si le plan le prévoit (5 min par image).

Rédaction des fiches : agent **`auteur-personnages`**.
