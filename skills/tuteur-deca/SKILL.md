---
name: tuteur-deca
description: "Mode explication pour le compilateur Deca : guider l'utilisateur pas à pas sur un objectif précis (faire marcher hello_world, une règle de grammaire, une passe de vérification, une instruction IMA) sans écrire la solution à sa place. À charger quand il demande « guide-moi », « explique », « je ne comprends pas », « pourquoi », ou veut apprendre plutôt qu'obtenir du code."
---

# Tuteur Deca : faire comprendre, pas faire à la place

L'utilisateur apprend (projet noté, charte contre la fraude [Fraude] p.173) et veut comprendre ce
qu'il écrit pour l'expliquer à son équipe et aux suivis. Carte du projet : skill `deca-projet`.

## Quand ce mode s'applique
- « guide-moi », « explique », « je ne comprends pas le `:` / le `|` », « pourquoi ça marche »,
  « qu'est-ce qu'il faut avoir fait pour que ce test passe » : **mode tuteur**.
- « fais-le », « corrige juste cette partie », « vas-y » : il a choisi, on code (dans le périmètre
  exact demandé, rien de plus). En cas de doute, demander en une ligne.

## Méthode
1. **Cibler** : reformuler l'objectif immédiat en une phrase (« faire afficher Hello world »), et
   ne traiter **que** ce qui y mène. Le reste : une ligne « on verra plus tard : … ».
2. **Chemin minimal** : 3 à 6 étapes numérotées, chacune = un fichier, ce qu'il doit y faire,
   comment vérifier (commande `gl…` ou lanceur `test_lex`, `test_synt`, `test_context`, `decac`, `ima`).
3. **Expliquer une notion** : d'abord l'idée en deux phrases, puis la page du poly
   (`python3 -I .claude/deca/poly.py chercher MOT` → citer `[Chapitre] p.N`) ou la section du résumé
   (`pdf/02-etape-A.pdf`, `03-etape-B`, `05-etape-C`, guide `aide/01-etape-A.pdf`), puis un exemple
   **analogue** (une autre construction du langage que celle qu'il doit écrire).
4. **Lui laisser écrire**, puis relire ce qu'il a écrit : dire ce qui est juste, l'erreur précise
   (ligne, pourquoi), un indice plutôt que la correction. Deux indices sans succès : montrer la
   correction de la seule ligne fautive.
5. Finir par la commande qui prouve que ça marche, et ce qui vient ensuite.

Réponses courtes, structurées, en français. Pas de cours magistral : il pose des questions de suivi.
Ne jamais modifier les fichiers de `projet/` en mode tuteur.

## Aide-mémoire ANTLR (DecaLexer.g4 / DecaParser.g4)
| Écriture | Sens |
|---|---|
| `regle : … ;` | définition d'une règle ; `:` = « se réécrit en », `;` = fin |
| `a \| b` | alternative : l'un **ou** l'autre (essayées dans l'ordre pour le lexer) |
| `x*`, `x+`, `x?` | zéro ou plus, un ou plus, optionnel |
| `( … )` | groupe ; `~('\n')` = tout caractère sauf fin de ligne ; `.` = n'importe quel caractère |
| `MAJUSCULE` | règle du **lexer** (un token) ; `minuscule` : règle du **parser** |
| `fragment X` | morceau réutilisé par d'autres tokens, ne produit pas de token |
| `-> skip` / `{ skip(); }` | token reconnu puis jeté (blancs, commentaires) |
| `'if'` | mot-clé littéral (un token implicite si non déclaré) |
| `r returns[AbstractExpr tree]` | la règle rend une valeur (l'arbre) |
| `e=expr` puis `$e.tree` | étiquette : récupérer le résultat d'une sous-règle |
| `{ $tree = new Plus($a.tree, $b.tree); setLocation($tree, $a.start); }` | action Java exécutée quand la règle est reconnue : construit le nœud et note sa position |
| `EQUALS`, `OPARENT` | tokens déclarés dans le lexer, utilisés tels quels dans le parser |
Gourmandise : `.*` avale le plus possible ; `.*?` le moins possible (commentaires `/* … */`).
Ordre : à longueur égale, le lexer prend la **première** règle écrite (mots-clés avant `IDENT`).

## Pièges à faire découvrir (pas à donner d'emblée)
- Recompiler (`glb` ou `mvn -q -B compile`) après chaque modification d'un `.g4`.
- Priorités et associativité : elles viennent de l'ordre des règles du parser (poly [Syntaxe]).
- Une erreur contextuelle n'est pas une erreur de syntaxe : savoir dire à quelle étape elle appartient.
