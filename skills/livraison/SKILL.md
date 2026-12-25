---
name: livraison
description: "Terminer un sujet d'interface-perso : vérifications, README et décisions dans la même pull request, CI verte, message à Romain, fusion après sa validation. À utiliser quand une branche est prête à être proposée ou fusionnée."
---

# Livrer un sujet

Une petite pull request par sujet, sur une branche `claude/<sujet>`, à partir de `main` à jour.

## Avant d'ouvrir
1. Tests du serveur et de l'écran, migrations (skill `interface-tests`, agent `test-runner`).
2. Captures si l'écran a changé (skill `captures`).
3. Relecture : agent `reviewer`. En plus, agent `relecteur-securite` si le diff touche la connexion, les accès, les
   mails, les jetons, les fichiers reçus ou `pcd/`.
4. Dans la **même** pull request : `README.md` (état, ce qui reste), `docs/utilisation.md` si l'usage change, une
   décision dans `docs/decisions/NNNN-sujet.md` pour un choix important, `docs/preferences.md` après un retour de Romain.
5. Exemples fictifs de la nouveauté. Aucun secret ni donnée réelle : relire `git diff main...HEAD --stat`, puis le diff.
6. Après un conflit : `rtk grep -rn '<<<<<<<' .` ne doit rien rendre.

## Ouvrir
- `git push -u origin claude/<sujet>`, puis `gh pr create` avec un texte court : ce qui change pour Romain, ce qu'il
  doit essayer, les choix faits sans lui (*), ce qui n'a pas été vérifié.
- Si elle touche à la connexion, aux accès ou à l'envoi de mails, le dire **en première ligne**.
- CI : `gh pr checks <n°> --watch` en arrière-plan, une seule fois.

## Fusionner
Seulement ce que Romain a **essayé et validé**, avec une CI verte : `gh pr merge <n°> --merge --delete-branch`.
Lui rappeler ce qui attend encore sa validation. Installer sur PCD est une étape à part (skill `pcd`).

## Plans et journal
Un sujet en plusieurs tâches a son plan dans `docs/plans/AAAA-MM-JJ-sujet.md`, avec « (mécanique) » sur les tâches sans
jugement, et un journal `…-journal.md` à côté, une ligne par événement :
`Tâche N : faite (<hash>)`, `Choix : … — coût si faux : …`, `Reporté : …`.
