# Consigne : la synthèse globale du cours (modèle à adapter)

Lire d'abord `outils/consigne-resume.md` : préambule, macros, pièges LaTeX, compilation,
vérifications et interdits s'appliquent ici aussi. Différences ci-dessous.

## Fichier et préambule
`resumes/00-synthese-globale/00-synthese-globale.tex`, avec l'option `index` du style commun
(`\usepackage[index]{<style>}`). Indexer les notions avec `\idx{mot}` (affiche et indexe) ou
`\idxs{mot}` (indexe seulement). Terminer par `\imprimerglossaires` puis `\printindex`.

**Index : 150 à 300 entrées distinctes.** On indexe ce qu'un lecteur chercherait (une notion,
une commande, un sigle), pas chaque mot technique ; une notion = une entrée (pas de variantes
singulier/pluriel ou avec/sans article). `verifier_latex.py` compte les entrées et rend
« À CORRIGER » au-delà de 300 (`--index-max`).

## But
Un document unique qui **reprend toutes les notions importantes** du cours, **les range** dans un
ordre logique, **les explique** et **donne des exemples**. Ce n'est pas une concaténation des
résumés : réorganiser, relier les notions entre elles, éliminer les redites.
Longueur : <à fixer, par exemple 35 à 60 pages>.

## Sources (dans cet ordre de priorité)
1. Les résumés déjà écrits : `resumes/NN-*/*.tex`.
2. En cas de doute sur un détail seulement : `travail/diapos/*.txt`, `travail/poly/*.txt`.

## Plan
<plan en 6 à 10 chapitres, à écrire pour le cours>
Chaque chapitre commence par un encadré `retenir` de 3 à 6 points et contient au moins un
exemple. Pas d'encadré `video`. À la fin de chaque chapitre : « Pour aller plus loin : résumé NN
— Titre. » et, si pertinent, `\voirfin{label}`.

## Vérifications
`python3 -I outils/verifier_latex.py <fichier> --pages-figures --apercu /tmp/apercu-00` : OK exigé
(index compris), pages « à regarder » toutes vues.

## Rapport final (20 lignes au plus)
Fichier, nombre de pages, plan (une ligne), nombre d'entrées d'index, avertissements restants.
