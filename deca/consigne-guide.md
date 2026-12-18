# Consigne : guides de marche à suivre du projet Deca (`aide/`)

But : pour chaque étape du compilateur (A, B, C, extension), un PDF qui dit **quoi écrire, dans
quel fichier du squelette, dans quel ordre et pourquoi**, avec les pages du polycopié à lire.
Lecteurs : les membres de l'équipe gl24, qui ont le poly et les résumés de cours. Le guide **ne
donne pas la solution** : un ou deux cas montrent la forme du code, le reste est à écrire (charte
contre la fraude, poly [Fraude] p.173).

## Modèle à imiter
`aide/src/01-etape-A/` (validé) : document maître `01-etape-A.tex` (titre, encadré « ce que
contient / ne contient pas », table des matières, `\input{sections/NN-nom}`) et une section par
fichier dans `sections/`. Lire le maître et **deux** sections (`04-lexer.tex`, `10-checklist.tex`)
avant d'écrire ; ne pas tout relire.

## Fichiers
- Nouveau guide : `aide/src/NN-etape-X/NN-etape-X.tex` + `aide/src/NN-etape-X/sections/*.tex`
  (`02-etape-B`, `03-etape-C`, `04-extension-trigo`…). Figures éventuelles : `…/figures/`.
- Style commun : `aide/src/commun/aide.sty` : **ne pas le modifier** (demander à la session
  principale si une macro manque). Le `aide/Makefile` non plus.
- Le PDF est produit dans `aide/NN-etape-X.pdf` ; seuls les PDF d'`aide/` sont suivis par git.

## Macros et environnements (`aide.sty`)
| Usage | Écriture |
|---|---|
| Titre du document | `\aidetitre{Titre}{Sous-titre}{Titre court d'en-tête}` |
| Renvoi au poly | `\poly{SyntaxeContextuelle}{75--78}` (nom de chapitre exact, voir `poly.py chapitres`) |
| Renvoi à un résumé | `\resume{03-etape-B}` (fichier de `pdf/`) |
| Code en ligne, chemin, decac | `\code{verifyExpr}`, `\fichier{src/main/java/…/Plus.java}`, `\decac` |
| Encadrés | `lire` (pages à lire en tête de section), `afaire[ : titre]`, `pourquoi`, `piege`, `averifier` (point à trancher avec l'équipe ou l'enseignant) |
| Code | environnements `java`, `deca`, `antlr`, `shell`, `sortie` (listings) |

Labels sans `:` : `sec-verif-expr`, `tab-regles`.

## Structure attendue d'un guide d'étape
1. Vue d'ensemble : ce que l'étape prend en entrée et produit, schéma des passes.
2. Organisation : répartition possible dans l'équipe, ordre conseillé, dépendances.
3. Une section par tâche (fichier ou groupe de classes du squelette) : encadré `lire`, point de
   départ (ce que contient déjà le squelette, avec les « A FAIRE » trouvés par grep), ce qu'il faut
   écrire, un exemple court, `piege`, comment tester (fichier `.deca` et commande).
4. Tests de l'étape : où ranger les `.deca`, règles de `test-deca.sh` (skill `deca-tests`).
5. Liste de contrôle finale (cases à cocher), comme `10-checklist.tex`.
Longueur indicative : 15 à 25 pages.

## Sources (ne pas les lire en entier)
- Polycopié : `python3 -I .claude/deca/poly.py chercher <mots>` puis `page N [M]` pour les seules
  pages utiles. Jamais de `pdftotext` du poly entier.
- Résumé détaillé du poly : `resumes/10-polycopie-detaille/parties/*.tex` (`rtk grep -n`).
- Squelette : `projet/src/main/java/fr/ensimag/deca/` (`rtk grep -rn "A FAIRE"`, lire les classes
  citées par morceaux). Carte : skill `deca-projet`.
- Ce que l'équipe a déjà fait : `git -C projet log --oneline -20`, `projet/docs/`.
Toute affirmation technique doit venir du poly ou du code ; sinon, encadré `averifier`.

## Vérification (obligatoire avant de rendre)
1. `make -C aide NN-etape-X` : doit afficher `OK`, sans référence indéfinie.
2. Aperçus : `pdftoppm -r 50 -png aide/NN-etape-X.pdf /tmp/apercu-aide-NN/p` puis regarder avec
   Read **toutes** les pages avec tableaux, listings longs ou schémas (et deux ou trois autres) :
   débordement dans la marge, tableau coupé, encadré vide en bas de page. La session principale
   peut ensuite confier une relecture complète à l'agent `verif-visuel`.
3. Aucun fichier de build laissé dans `aide/` (`make -C aide clean`).

## Rapport (20 lignes maximum)
Fichiers créés, nombre de pages, sections, renvois au poly utilisés, points `averifier` laissés,
résultat de `make`, défauts visuels restants.
