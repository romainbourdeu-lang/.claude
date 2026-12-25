---
name: interface-projet
description: "Carte du code d'interface-perso (noyau, modules, écran), contrat d'un module et liste de contrôle pour en ajouter ou en modifier un. À charger avant d'explorer le code, de planifier ou d'implémenter une fonctionnalité."
---

# Le projet en une page

Django + DRF + PostgreSQL (`serveur/`), React + TypeScript + Vite (`web/`), le tout dans Docker.
Un petit noyau, des modules isolés : `taches`, `mails`, `projets`, `depot`, `ged`, `appareils`.

| Je cherche | Où |
|---|---|
| Liste des modules actifs, réglages | `serveur/config/settings.py` (`MODULES`) |
| Contrat d'un module (serveur) | `serveur/noyau/modules.py`, et `serveur/modules/<nom>/module.py` |
| Contrat d'un module (écran) | `web/src/modules/index.ts` (`ModuleWeb`) |
| Relier des éléments entre modules | `serveur/noyau/elements.py`, `web/src/liens.tsx` |
| Connexion, verrou, sessions | `serveur/noyau/acces.py`, `serveur/noyau/connexions.py`, `web/src/Connexion.tsx` |
| Appels à l'API, données gardées | `web/src/api.ts`, `web/src/donnees.ts` |
| Adresse et navigation (`#/module/…?tache=12`) | `web/src/navigation.ts`, `web/src/panneau.tsx` |
| Couleurs et tailles / icônes | `web/src/theme.css` / `web/src/icones.tsx` |
| Travail du matin | `manage.py quotidien`, `quotidien.py` des modules |
| Exemples fictifs | `exemples.py` de chaque module |
| Pourquoi un choix a été fait | `docs/decisions/` (`rtk grep -il <mot> docs/decisions/*`) |

`docs/conception.md` est long et en partie dépassé : `rtk grep -n`, jamais en entier.

## Ajouter ou modifier un module
Lire d'abord `docs/modules.md` (court). Puis contrôler :
1. Aucun `import` d'un module vers un autre, ni côté serveur ni côté écran : tout passe par le noyau.
2. L'API verrouillée répond 423 partout sauf `/api/session/` : ne pas créer d'exception.
3. Une page lit la base et dit de quand datent les données ; elle n'attend jamais une source externe.
4. Un fil d'exécution qui touche la base ferme sa connexion. Un seul processus gunicorn.
5. Exemples fictifs assez nombreux pour juger, et `retirer` qui les enlève.
6. Tests du module, sans aucun appel au vrai réseau.
7. Migration : une seule par sujet ; si une autre branche en ajoute une au même module, renuméroter avant la fusion.
8. Ctrl+P : `chercher` et `creer` si le module a des éléments.
9. Écran à 360 px et sur PC, thèmes clair et sombre (skill `captures`).
10. README et, pour un choix important, un fichier dans `docs/decisions/`, avec (*) sur ce qui reste à confirmer.
