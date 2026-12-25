---
name: captures
description: "Vérifier un changement visuel d'interface-perso par des captures d'écran : application d'essai avec exemples fictifs, Chromium, téléphone 360 px et PC, thèmes clair et sombre, fuseau de Paris. À utiliser après toute modification de l'écran."
allowed-tools: Bash(outils/claude/essai.sh *), Bash(node .claude/skills/captures/capture.mjs *)
---

# Captures d'écran

**Avant de toucher au visuel : lire `docs/preferences.md`** (court, il fait foi).

1. Application d'essai : `outils/claude/essai.sh lancer`, puis `outils/claude/essai.sh exemples`
   (compte jetable `essai` et données fictives). Elle prend le port 8000 : arrêter d'abord une installation locale.
2. Captures, dans le dossier temporaire de la session :
   `node .claude/skills/captures/capture.mjs <dossier> accueil=#/ taches=#/taches fiche='#/taches?tache=1'`
   Quatre images par écran : téléphone et PC, sombre et clair. Le script signale aussi les débordements
   horizontaux et les erreurs de la console.
3. Relecture : agent `verif-visuel`, avec la liste des images et ce qui doit être visible. Ne pas ouvrir toutes les
   images dans la session principale : une ou deux suffisent pour juger le style.
4. Montrer à Romain les images utiles. C'est lui qui valide le visuel.
5. `outils/claude/essai.sh arreter`.

## À contrôler
- Rien ne déborde à 360 px ; la barre du bas ne cache rien.
- Couleurs de `theme.css` seulement ; une couleur a toujours un sens (voir `docs/preferences.md`).
- Traits de 1 px, surfaces collées, coins presque droits. Pas de cartes flottantes ni de grands vides.
- Textes : vocabulaire de `docs/preferences.md`, français simple.

Notifications et empreinte ne marchent qu'en HTTPS ou sur `localhost` : ne pas conclure à un bug ailleurs.
