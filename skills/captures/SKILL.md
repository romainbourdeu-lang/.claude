---
name: captures
description: "Vérifier un changement visuel de Conv'IA par des captures d'écran (jsdom n'applique pas le CSS) : base de démonstration, vite, Chromium piloté par playwright-core, deux thèmes, relecture par l'agent verif-visuel. À utiliser après toute modification d'interface."
---

# Captures d'écran

Méthode complète : `docs/dev-environment.md`, section « Captures d'écran ». Résumé :

1. **Base de démonstration** : `SEED_OUT=tests/visual/out/demo.db SEED_IMAGES=/mnt/d/ConvIA/images-bench npx vitest run -c vitest.visual.config.ts` (soirée « Ce soir, la bande », portraits, illustration, photo). Pour un nouvel écran, enrichir `tests/visual/seed.visual.ts`.
2. **Serveur** : `npx vite --port 5199` (détaché ; pas 1420, pour ne pas gêner un `npm run dev`).
3. **Navigateur** : `playwright-core` + Chromium installés **dans le scratchpad**, hors du projet. Écrire le script dans le scratchpad (il n'est pas versionné) :
   - ouvrir d'abord `http://localhost:5199/__vide` (même origine) ;
   - écrire la base dans IndexedDB : base `convia`, magasin `db`, clé `main`, octets de `demo.db` **servis par une route Playwright** (pas en argument : la mémoire déborde) ;
   - ouvrir l'appli **ensuite** (sinon son premier chargement écrase la base) ;
   - intercepter `http://127.0.0.1:8089/**` pour répondre en faux LLM.
4. **Thèmes** : capturer **Néon** (défaut) et **Stellaire** (`theme-neon` / `theme-stellaire` sur `<html>`, ou réglage `theme`). Taille de fenêtre réaliste (1280×800 et 1920×1080).
5. **Relire** : agent **`verif-visuel`** (liste des captures + ce qui doit être visible) ; ne pas ouvrir toutes les images dans la session principale.
6. **Livrer** : captures définitives dans `docs/visuel/AAAA-MM-JJ-vX-Y/`.

Rappels du projet : couleurs, polices et formes = variables CSS des thèmes (`src/app/theme.css`, `src/app/themes/*.css`), pas de couleur en dur ; une fenêtre modale dans un cadre biseauté (`clip-path`) passe par `createPortal`.
