---
name: resume-latex
description: "Écrire, corriger ou relire un résumé de cours en LaTeX (fiche de révision, résumé par thème, synthèse globale) : méthode de fusion diapos + transcription, conventions du style commun (cours.sty / pgl.sty), glossaire partagé, renvois, pièges LaTeX connus, boucle compilation → vérification → aperçu, format du rapport. À charger avant d'écrire ou de confier un résumé."
---

# Résumés de cours en LaTeX

**La consigne du projet prime** : `outils/consigne-resume.md` (macros propres au cours, labels de
renvoi, modèles à imiter, longueur, interdits). Ce skill donne la méthode commune.

## Répartition du travail
| Quoi | Qui |
|---|---|
| Choisir les thèmes, découper, valider le premier résumé avec l'utilisateur | session principale |
| Écrire un résumé de thème (lit les grosses sources lui-même) | agent `redacteur-resume`, un par thème, via la pile |
| Vérifier le fond par rapport aux sources | agent `relecteur-fond` (lecture seule, parallélisable) |
| Compiler et corriger le mécanique (clé, débordement, référence) | agent `verif-latex`, ou `python3 -I outils/verifier_latex.py` direct |
| Regarder les pages rendues | agent `verif-visuel` sur les PNG de `--apercu`, d'abord les pages de `--pages-figures` |
| Poser toute la chaîne d'un thème dans la pile | `outils/poser_theme.sh NN-theme "Sources : …" ["Renvois … Exemples …"]` (`--essai` pour voir sans poser) |
| Synthèse globale (à partir des résumés, pas des sources brutes) | `redacteur-resume` avec `outils/consigne-synthese.md` |

La session principale **ne lit jamais** diapos, transcriptions ou polycopié en entier : c'est ce
qui fait exploser le contexte. Pour une question précise : `rtk grep -n` ciblé ou agent `summarizer`.

## Méthode de rédaction (un thème)
1. Lire la consigne du projet puis **un résumé déjà validé** (le modèle à imiter) et l'en-tête du
   `.sty` commun. Lister les clés du glossaire : `grep -oE '(entry|acronym)\{[^}]+\}' resumes/commun/glossaire.tex`.
2. Lire les diapos du thème en entier (elles sont courtes) ; lire la transcription **par morceaux**
   (offset/limit) en notant les horodatages `[mm:ss]` des passages utiles.
3. Plan : suivre l'ordre logique des diapos ; 4 à 8 sections ; chaque section commence par
   `\label{sec-<theme>-<notion>}` et `\src{diapos 12--15 ; vidéo \vt{mm:ss}}`.
4. Contenu :
   - tout ce qui est important dans les diapos y est, **expliqué** (pas recopié) ;
   - définitions dans `definition`, exemples concrets dans `exemple` + `lstlisting` ou TikZ ;
   - pièges dans `attention`, conseils dans `astuce`, fin de section importante : `retenir` (3 à 6 points) ;
   - ce que l'enseignant ajoute **seulement à l'oral** : encadré `video` avec `\vt{mm:ss}` ;
   - termes du glossaire à leur première occurrence par section : `\g{cle}`, `\gp{cle}`, `\G{cle}`.
5. **Ne rien inventer.** Un détail absent des sources n'est pas affirmé ; un exemple construit
   pour illustrer est dit « illustratif ». Corriger en silence les erreurs évidentes de Whisper
   (noms d'outils, termes techniques), signaler les passages inaudibles dans le rapport.
6. Compiler et vérifier (ci-dessous) jusqu'à « OK ».

## Conventions du style commun
- Préambule : `\documentclass[11pt,a4paper]{article}` ; `\usepackage{xr-hyper}` **avant** le style
  si des renvois sont utilisés ; `\usepackage{<style>}` ; `\loadglsentries{glossaire}` ;
  `\usepackage{renvois}` ; puis titre (`\pgltitre` ou `\courstitre`{titre}{sous-titre}{court}{sources}),
  `\tableofcontents`, `\clearpage`, sections, `\imprimerglossaires`.
- Encadrés : `definition[label]{Titre}`, `exemple[titre]`, `attention[]`, `astuce[]`, `retenir[]`, `video[]`.
- En ligne : `\code{…}` (échapper `~ ^ # _ { } %`), `\kw{mot-clé}`, `\nt{non-terminal}`, `\src{}`, `\vt{}`.
- Code : `\begin{lstlisting}[style=…]` (styles listés en tête du `.sty`).
- Renvois : `\voir{label}` / `\voirfin{label}`, **seulement** avec les labels listés dans la consigne.
- Glossaire : n'utiliser que des clés existantes ; en ajouter une si un terme important manque
  (clé ASCII minuscule, même format) ; ne jamais modifier ni supprimer une entrée existante.

## Pièges LaTeX connus
- **Pas de `:` dans les labels** (babel-french le rend actif) : `sec-git-rebase`, pas `sec:git:rebase`.
- Pas de `\verb` dans un argument de macro, un titre de section ou d'encadré : utiliser `\code`.
- Une ligne de tableau ne commence pas par `(` ou `[` juste après `\\` : mettre `{}` devant.
- Argument optionnel contenant `]` : entre accolades, `[{titre [x]}]`.
- Tableaux larges : colonnes `p{…}` ou `tabularx`, jamais `l` pour du texte long.
- TikZ : ne pas nommer un style `cm`, `tr`, `bl` (conflit avec des clés TikZ) ; préférer `noeud`, `boite`.
- Titre orphelin en bas de page : `\needspace{10\baselineskip}` avant la section ; un `\needspace`
  déplace tout ce qui suit : **revérifier les aperçus** des pages suivantes après en avoir ajouté un.
- Schéma TikZ ou tableau trop large : `\resizebox{\linewidth}{!}{…}` (ou `\scalebox{0.9}`) plutôt
  que de rétrécir la police à la main ; vérifier ensuite que le texte reste lisible sur l'aperçu.
- `longtable` + `tabularx` donnent « ignored error: Infinite glue shrinkage » dans le journal :
  **bénin**, déjà ignoré par `verifier_latex.py`. Ne pas chercher à le corriger.
- `\vt{mm:ss}` : citer le **début** d'un paragraphe `[mm:ss]` de la transcription (pas une heure
  estimée) ; `outils/verifier_vt.py` contrôle tous les horodatages d'un coup.
- `\\` dans un titre : avertissement hyperref sans effet (ignoré par le vérificateur).
- Contrôles zsh : un glob sans correspondance est une erreur (`no matches found`) ; tester avec `ls` ou `(N)`.

## Compilation et vérification (obligatoires)
```bash
python3 -I outils/verifier_latex.py resumes/NN-theme/NN-theme.tex            # compile + analyse
python3 -I outils/verifier_latex.py resumes/NN-theme/NN-theme.tex --pages-figures --apercu /tmp/apercu-NN
python3 -I outils/verifier_vt.py resumes/NN-theme/NN-theme.tex     # horodatages contre la transcription
```
`--pages-figures` liste les pages qui portent un TikZ, un `tabularx` ou un `longtable` : ce sont
celles à regarder **toutes** dans les aperçus (les défauts y sont presque toujours), plus la page
de titre. `verifier_vt.py` rend une ligne par horodatage faux (au-delà de la vidéo, illisible,
intervalle à l'envers) ou approximatif (milieu de paragraphe), avec le début du paragraphe cité ;
`--tout` affiche aussi les bons, pour le relecteur.

**Longueur** : respecter la fourchette de la consigne. Au-delà, couper d'abord les redites entre
sections et les exemples en double, pas les définitions ni les pièges.
Il rend `OK` ou `À CORRIGER` avec : erreurs (fichier:ligne), références indéfinies, labels en double,
débordements > 5 pt, clés de glossaire inconnues, nombre de pages. Code de retour 0 exigé.
Les fichiers de compilation vont dans `build/NN-theme/` (le script le détecte d'après le Makefile),
jamais à côté du `.tex`. Un document qui lit le `.aux` d'un autre (xr-hyper) se compile **après**
lui (le Makefile le sait). Livraison : `make all` (PDF à plat dans `pdf/`) ; `make NN-theme` ;
`make verifier` ; `make clean`.

## Rapport final d'un rédacteur (20 lignes au plus)
Fichier écrit et nombre de pages ; plan (une ligne) ; entrées de glossaire ajoutées ; sortie de
`verifier_latex.py` ; points douteux des sources (passages inaudibles, diapos manquantes,
contradictions diapo / oral, exemples illustratifs ajoutés).
