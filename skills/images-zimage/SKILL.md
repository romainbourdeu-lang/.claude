---
name: images-zimage
description: "Générer et tester des images de Conv'IA avec Z-Image Turbo et stable-diffusion.cpp (sd-cli Windows) : scripts de banc, règle des mineurs, visage figé et graine, partage de la VRAM avec llama-server. À utiliser pour tout travail sur les images (portraits, illustrations, onglet de génération)."
---

# Images (Z-Image Turbo, stable-diffusion.cpp)

## Où
- **Service** : `src/domain/images/` (prompts écrits par le LLM : `prompts.ts` ; service). Rust : `src-tauri/src/` (lancement de `sd-cli`, `images.rs`).
- **Décision et spec** : `docs/superpowers/specs/2026-10-23-images-decision.md`, `…-v3-images-design.md` ; architecture : `docs/architecture.md` (section images).
- **Bancs** (hors appli, sd-cli.exe Windows dans `%USERPROFILE%\ConvIA-sd`) : `tests/images/run-images.sh` (choix du modèle), `run-ressemblance.sh` (visage figé), `run-ram.sh` (réglages mémoire). Lire l'en-tête de chaque script pour l'usage. Résultats : `D:\ConvIA\images-bench` (`/mnt/d/ConvIA/images-bench`).
- **Modèles** : `C:\ConvIA\image-models` (ceux de l'utilisateur, **lecture seule**), `D:\ConvIA\image-models` (dev : Z-Image, FLUX, Chroma, RealVisXL…). Z-Image = diffusion Q8 6,3 Go + encodeur Qwen3-4B Q4 2,4 Go + VAE 0,3 Go.
- `run-e2e-app.sh` (banc dans l'appli) : **seulement si l'utilisateur le demande**.

## Règles
- **Jamais de mineur** : refus si l'âge de la fiche < 18 ans ; « adult » + l'âge dans chaque prompt de personnage ; refus de tout texte évoquant un mineur (`images/prompts.ts`). Ne jamais affaiblir ces contrôles ; les tester pour toute nouvelle entrée de texte (onglet de génération libre compris).
- **Ressemblance** : visage figé (`facePrompt`, anglais) réutilisé mot pour mot + graine fixe par personnage (`imageSeed`).
- **VRAM (12 Go)** : `llama-server` et `sd-cli` ne tiennent pas ensemble. L'appli arrête le LLM, génère, puis relance `llama-server` sur un autre port (`ChatView` recrée le moteur). Avant un banc d'images : `scripts/llm.sh down`.
- Rendu le plus réaliste possible ; ~5 min par image acceptées par l'utilisateur. Bancs longs : détachés (skill `banc`).
- Pas d'image envoyée par l'utilisateur ; pas d'envoi spontané d'images par les personnages (décisions de l'utilisateur).

## Vérifier une image
Agent **`verif-visuel`** pour relire des images ou des planches (ressemblance, défauts, respect du prompt) sans charger les images dans la session principale.
