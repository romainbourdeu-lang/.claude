---
name: deca-projet
description: "Carte du compilateur Deca (decac) de l'équipe dans projet/ : étapes A, B, C, fichiers du squelette à modifier, chapitres et pages du polycopié, résumés de cours à citer, commandes Maven et lanceurs. À charger avant d'explorer, d'expliquer, de planifier ou d'implémenter quoi que ce soit dans le compilateur, et avant d'écrire un guide aide/."
---

# Projet Deca (compilateur `decac`)

Le dépôt de l'équipe (gl24) est le sous-module **`projet/`** (l'ancien nom `gl24/` apparaît encore
dans `aide/` et dans de vieux messages). Toutes les commandes Maven et de test se lancent **dans
`projet/`** ; git aussi (`git -C projet …`) : c'est un dépôt à part, partagé avec l'équipe (skill `git-equipe`).
Pour **expliquer** à l'utilisateur plutôt que coder à sa place : skill `tuteur-deca`.

**Ne pas réexplorer** ce que cette carte donne déjà. Pour le reste : `rtk grep` ciblé, ou l'agent
`code-explorer` pour une zone entière. Les tests et la CI : skill **`deca-tests`**.

## Les trois étapes
| Étape | Fait quoi | Code à écrire (dans `projet/src/main/`) | Poly (pages PDF) | Résumé |
|---|---|---|---|---|
| A | lexer + parser ANTLR → arbre abstrait ; décompilation `-p` | `antlr4/fr/ensimag/deca/syntax/DecaLexer.g4`, `DecaParser.g4` (actions qui construisent l'arbre), `decompile()` des classes de `tree/` | [Lexicographie] 53, [Syntaxe] 57, [SyntaxeAbstraite] 61, [Decompilation] 65, [ANTLR] 189 | `02-etape-A` |
| B | vérifications contextuelles en 3 passes, décoration de l'arbre ; option `-v` | `verifyXxx()` des classes de `tree/`, `context/` (`EnvironmentExp`, `EnvironmentType`, types, définitions) | [SyntaxeContextuelle] 73 (passes 1-3 : 80-89, environnement 92), [ArbreEnrichi] 203 | `03-etape-B` |
| C | génération de code IMA | `codeGenXxx()` des classes de `tree/`, paquet `codegen/` (vide au départ) | [Semantique] 99, [MachineAbstraite] 105, [ConventionsLiaison] 113, [Gencode] 207, [Ima] 225 | `05-etape-C` |
| Ext. | TRIGO (`Math.decah`, flottants) | bibliothèque standard | [Consignes] 49, [BibliothequeStandard] 97 | `06-flottants` |

Le « sans objet » (sous-langage sans classes, rendu intermédiaire) : [ExempleSansObjet] 17,
[RenduIntermediaire] 23. Options de `decac` (`-b -p -v -n -r X -d -P -w`) et format des messages
d'erreur `fichier.deca:ligne:colonne: message` : [Decac] 103-104. Tests : [Tests] 143.
Conventions de codage : [ConventionsCodage] 161. Exemple complet avec objets à travers les trois
étapes : [Exemple] 179.

## Polycopié : ne jamais le relire en entier
`python3 -I .claude/deca/poly.py chercher MOT [MOT…]` (pages où apparaissent les mots, sans casse ni
accents), `… page N [M]` (texte de quelques pages), `… chapitres` (table ci-dessus, à jour). Les
numéros sont ceux du PDF, ceux de `\poly{Chapitre}{NN}` dans `aide/`. Ne pas boucler sur
`pdftotext -f p -l p` : le script garde le texte dans `<racine>/build/poly/` (jamais dans `.claude/`,
dépôt public). PDF : `sources/polycopie/` ou, à défaut, `global/doc/poly-projet-GL.pdf` (suivi par git).

Avant le poly, regarder le **résumé détaillé** : `resumes/10-polycopie-detaille/parties/*.tex`
(labels `sec-poly-*` : `rtk grep -n 'label{sec-poly' resumes/10-polycopie-detaille/parties`), et les
résumés par thème (`resumes/NN-*/`, PDF dans `pdf/`). Ce sont des données déjà vérifiées.

## Squelette (`projet/src/main/java/fr/ensimag/deca/`)
- `DecacMain` (ligne de commande) → `CompilerOptions` (options) → `DecacCompiler.compile()` →
  `doCompile()` : `doLexingAndParsing()` (étape A), puis `prog.verifyProgram(this)` (B), puis
  `prog.codeGenProgram(this)` (C), puis écriture du `.ass`.
- `tree/` (66 classes) : un nœud par construction de la syntaxe abstraite ; chaque classe porte
  `decompile`, `verifyXxx`, `codeGenXxx`, `prettyPrintChildren`, `iterChildren`.
- `context/` : types (`IntType`, `FloatType`, `ClassType`…), définitions, environnements.
- `syntax/` : `AbstractDecaLexer`, `AbstractDecaParser`, erreurs de syntaxe. `tools/` : `SymbolTable`.
- `../ima/pseudocode/` (paquet `fr.ensimag.ima.pseudocode`) : instructions IMA (`LOAD`, `STORE`, `BSR`…) et `IMAProgram`.
- Ce qui reste à faire : `rtk grep -rnE 'A FAIRE|not yet implemented|UnsupportedOperation' projet/src/main/java`
  (au 18/12 : surtout `tree/`, puis `context/`).

## Commandes (dans `projet/`)
| But | Commande |
|---|---|
| Compiler (régénère le parser ANTLR) | `mvn -q -B compile` ; avec les tests : `mvn -q -B test-compile` |
| Tests JUnit | `mvn -q -B test` (un seul : `mvn -q -B test -Dtest=SymbolTest`) |
| Tests Deca (tous / filtrés) | `./test-deca.sh` / `./test-deca.sh syntax invalid` (skill `deca-tests`) |
| Lexer, parser, contexte seuls | `src/test/script/launchers/test_lex F.deca`, `test_synt F.deca`, `test_context F.deca` |
| Compiler un `.deca` | `decac F.deca` (→ `F.ass`), `decac -p F.deca` (décompile), `decac -v F.deca` (s'arrête après B) |
| Exécuter | `ima F.ass` |

`decac` est le script `projet/src/main/bin/decac` (à mettre dans le `PATH`) ; `ima` vient de
l'environnement Ensimag (voir `resumes/12-site-projet-gl`, section machine personnelle).
`test-deca.sh` vérifie leur présence. Dans `CompilerOptions`, seules `-b`, `-P` et `-d` sont codées
au départ : `-p`, `-v`, `-n`, `-r X`, `-w` sont à écrire ([Decac] 103).

## Raccourcis et VS Code
- Alias zsh de l'utilisateur (`gl-aliases.zsh`, `glhelp`) : `glb` (compiler), `glr f.deca`
  (decac + ima), `gldp` (`-p`), `glv` (`-v`), `gllex`/`glsynt`/`glctx`, `glt` (mvn test), `gltj`
  (JUnit), `glts` (scripts des enseignants), `glall` (tous les `.deca`), `glcov` (JaCoCo). Les citer
  quand on explique à l'utilisateur ; les agents utilisent les commandes complètes.
- Déboguer avec des points d'arrêt : `projet/.vscode/launch.json` (« decac : fichier .deca ouvert »,
  « decac : options à saisir », `ManualTestLex`/`Synt`/`Context` sur le fichier ouvert), tâches
  `mvn compile` / `mvn test-compile` en `preLaunchTask` (`tasks.json`). Ouvrir le `.deca`, F5.
  Point d'arrêt utile : l'action ANTLR dans `DecaParser.java` généré (`target/generated-sources`),
  ou le `verifyXxx` / `codeGenXxx` du nœud. Le dossier `.claude/` est exclu de l'import Java.

## Pièges connus
- Après une modification d'un `.g4`, **recompiler** (`mvn compile`) avant `test_synt` : les lanceurs
  utilisent `target/classes`.
- Associativité : `a - b - c` = `(a - b) - c` ; la décompilation met des parenthèses partout
  ([Decompilation] 66-68). La décompilation doit être idempotente (`decac -p` deux fois = même texte).
- Messages d'erreur : `fichier.deca:L:C: message`, un seul par exécution ; `decac` rend 1 en cas d'erreur.
- Les règles contextuelles ont des numéros (règle 3.24, 3.39…) : les citer dans les commentaires et
  les tests, c'est ce que les enseignants vérifient. `projet/docs/liste_erreurs.txt` recense les
  messages d'erreur contextuels déjà écrits avec leur règle : le compléter à chaque nouveau message,
  et réutiliser le même texte plutôt que d'en inventer un autre.
- Ne jamais modifier les fichiers fournis par les enseignants sans nécessité : `src/test/script/*.sh`,
  `launchers/`, les tests `provided/`.

## Guides `aide/`
Guides « marche à suivre » par étape, en LaTeX : `aide/src/NN-etape-X/` (un `.tex` + `sections/`),
style `aide/src/commun/aide.sty`, `make` dans `aide/` (PDF à plat dans `aide/`, sources non suivies par
git). Les écrire avec l'agent `redacteur-guide` (consigne : `.claude/deca/consigne-guide.md`), jamais
dans la session principale.
