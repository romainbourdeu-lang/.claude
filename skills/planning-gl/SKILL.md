---
name: planning-gl
description: "Planning du Projet GL (Planner) et préparation des suivis : modifier le prévisionnel ou le réalisé via generer_planning.py, régénérer les PDF (planner2pdf.sh), dépendances visibles, initiales des ressources, rapport d'activité, slides et démo de suivi. À charger avant de toucher à planning/ ou projet/planning/, et avant de préparer un suivi."
---

# Planning et suivis

Guide complet : `planning/Planning.md` (lire seulement la section utile : `rtk grep -n '^#' planning/Planning.md`).

## Fichiers
| Fichier | Rôle |
|---|---|
| `planning/generer_planning.py` | **source de vérité** : produit les `.planner` (prévisionnel `prevu`, réalisé `realise`), vérifie qu'aucune tâche ne commence avant ses prédécesseurs |
| `planning/planner2pdf.sh` (+ `planner2html.py`, `xsl/`) | `.planner` → PDF A3 paysage (Gantt avec flèches de dépendance rouges, colonne « Dépend de », initiales) sans Planner |
| `Planning.planner` / `Realisation.planner` (+ `.pdf`) | prévisionnel / réalisé (dates réelles d'après l'historique git, avancement) |
| `projet/planning/` | **version d'équipe** (dépôt gl24) ; `planning/` à la racine = copie perso |

Équipe (initiales dans le Gantt) : Bastien B, Etienne E, Jeanne J, Lucas L, Romain R. Créneaux de
2 h, lundi-vendredi ; chômés : 23, 24, 25, 31 déc., 1er janv. ; travaillés : 28-30 déc. Tâches en
« durée fixe ».

## Modifier le planning
1. Modifier `generer_planning.py` (fonctions `fonctionnalite`, `preparer_suivi`, `jalon`, `avec`),
   pas le `.planner` à la main : les enchaînements restent cohérents.
2. Générer dans la version d'équipe, puis **toujours** les deux PDF :
   ```bash
   python3 -I planning/generer_planning.py projet/planning/Planning.planner prevu
   python3 -I planning/generer_planning.py projet/planning/Realisation.planner realise
   planning/planner2pdf.sh projet/planning/Planning.planner projet/planning/Planning.pdf
   planning/planner2pdf.sh projet/planning/Realisation.planner projet/planning/Realisation.pdf
   cp projet/planning/*.planner projet/planning/*.pdf planning/
   ```
3. Vérifier que le PDF montre le changement (`pdftotext -f 1 -l 2 X.pdf - | rtk grep …`, ou
   `pdftoppm -r 40 -png` puis agent `verif-visuel`) : c'est le PDF que l'enseignant regarde.
4. Commit dans `projet/` seulement sur demande (`planning : …`), push jamais sans accord (skill `git-equipe`).

Une nouvelle fonctionnalité = ses quatre sous-tâches (voir « Façon de procéder » du guide), avec
ses prédécesseurs. Tout changement demandé par l'enseignant (dépendances, initiales…) se fait dans
le script, pas dans le PDF.

## Préparer un suivi
Un suivi : 30 min = 20 min d'avancement **noté** (l'enseignant joue le client) + 10 min de soutien
technique ; c'est la démo de fin de sprint (poly [Suivis], résumés `04-genie-logiciel`, `07-agilite-scrum`).
Retour du suivi 1 : manque d'organisation et de fil directeur. À produire :
- **rapport d'activité** : fait / prévu, écarts planning effectif ↔ prévisionnel **et leur
  explication** (c'est elle qui est évaluée) ; heures par tâche, réunions comprises ;
- **slides** avec un fil directeur : organisation du sprint, tâches faites, démo, sprint suivant ;
- **démo** du compilateur répétée et chronométrée (programmes `.deca` qui marchent vraiment :
  vérifier avec `test-runner` avant) ;
- **questions techniques** envoyées par mail une demi-journée avant ;
- documents propres au suivi (suivi 2 : spécification TRIGO, gestion des risques ; suivi 3 : état
  des docs et de l'architecture).
Mettre `Realisation.planner` à jour avant le suivi (dates réelles : `git -C projet log --since=…
--format='%ad %an %s' --date=short`) et décaler dans le prévisionnel ce qui a glissé.
Rédaction des documents : agent `generaliste` (ou `doc-writer` pour le mécanique) avec les chiffres
fournis par la session principale ; ne pas inventer d'heures ni d'avancement : les demander.
