---
name: deca-tests
description: "Infrastructure de test du compilateur Deca dans projet/ : test-deca.sh et son oracle pytest, rangement et en-têtes des .deca, JUnit 5 + Mockito, scripts des enseignants, CI GitLab (ci/suite.py, JaCoCo, métriques, Discord). À charger avant d'écrire, lancer ou analyser des tests, et avant de toucher à .gitlab-ci.yml ou ci/."
---

# Tests et CI du projet Deca

Tout est dans le sous-module **`projet/`** ; les commandes se lancent depuis `projet/`. Carte du
compilateur : skill `deca-projet`. Règles des enseignants : poly [Tests] p.143-153
(`python3 -I .claude/deca/poly.py page 149 153`).

## Lancer
| But | Commande (dans `projet/`) |
|---|---|
| Tous les tests Deca | `./test-deca.sh` |
| Filtrer : chemins qui contiennent **l'un** des mots (OU) | `./test-deca.sh syntax`, `./test-deca.sh hello cond` ; pour un ET : `-- -k "syntax and invalid"` |
| Options pytest | `./test-deca.sh codegen -- -x` (1er échec), `-- --lf` (rejouer les échecs), `-- -v` |
| JUnit | `mvn -q -B test` ; une classe : `mvn -q -B test -Dtest=SymbolTest` |
| Tests des scripts de CI | `python3 -m pytest ci/tests -q` |
| Un fichier à la main | `src/test/script/launchers/test_synt F.deca`, `test_context F.deca`, `decac F.deca && ima F.ass` |

Codes de retour de `test-deca.sh` : 0 tout passe, 1 des tests échouent (pytest), 2 compilation
Maven ratée ou outil absent (`pytest`, `ima`, `java`, `mvn`), 5 aucun test ne correspond au filtre.
La fin de la sortie liste chaque échec (chemin + raison) ; le détail (diff, exception, commande
pour rejouer) est au-dessus. **Ne pas lire toute la sortie dans la session principale** : agent
`test-runner`, qui rend un résumé par étape.

## Outillage perso (racine Projet-GL, hors du dépôt de l'équipe)
- `./exec-test.sh NOM… | all [-- options pytest]` : même base `projet/src/test/deca`, oracle plus
  complet dans `tools/scripts-test/` (`coherence.py` : sortie du lexer, du parseur et du contexte
  cohérente avec le source ; `attendu.py` : comparaison au `.res`). Échecs nommés : CRASH, DÉLAI,
  INCOHÉRENT, ERREUR INATTENDUE, ERREUR ATTENDUE, ERREUR TROP TÔT, SORTIE DIFFÉRENTE. Mode d'emploi :
  `tools/scripts-test/README.md`. Tests des outils seuls : `python3 -m pytest tools/scripts-test/test_outils.py -q` (2 s ; `tools/scripts-test` entier relance aussi toute la base `.deca`, 4 min).
- `proposition-test/` : base de tests **à trier** (`README.md`) ; on copie les retenus dans
  `projet/src/test/deca/<etape>/<valid|invalid>/unprovided/`. Noms ASCII seulement
  (`common-tests.sh` refuse hors de `[0-9A-Za-z_/.+-]`) ; `objet-*` = langage complet.
- Conventions décidées par l'équipe (17/12) : `.res`/`.in` **à côté** du `.deca` ; erreur à
  l'exécution affichée « Erreur » ; `.res` d'un `codegen/invalid` = sortie avant l'erreur puis une
  ligne `Erreur` ; comparaison exacte (sauf `\r\n`) ; format des sorties des `invalid` syntax/context
  **pas encore fixé** (document de l'équipe attendu) : seule l'étape de l'erreur est vérifiée.
  Référence : `codegen/valid/unprovided/hello-world.deca`.

## L'oracle (`src/test/script/pytest/test_deca.py`)
Un test pytest par `.deca` de `src/test/deca/`. Ce qui est vérifié dépend des deux premiers dossiers :

| Dossier | Vérifié |
|---|---|
| `syntax/valid` | `test_synt` ne signale aucune erreur |
| `syntax/invalid` | `test_synt` s'arrête sur une erreur `nom.deca:L:C: …` |
| `context/valid` | `test_context` sans erreur |
| `context/invalid` | `test_synt` sans erreur, puis `test_context` s'arrête sur une erreur |
| `codegen/valid`, `perf`, `interactive` | `decac` compile, `ima` tourne sans erreur, sortie = `NOM.res` exactement (pas de `.res` : *skipped*) ; `NOM.in` = entrée clavier |
| `codegen/invalid` | `decac` compile, `ima` s'arrête sur une erreur d'exécution |

Sous ces dossiers, les sous-dossiers sont libres : `provided/` (fournis par les enseignants, ne pas
modifier), `unprovided/` (les nôtres), puis des thèmes. Un `.deca` rangé ailleurs, un fichier sans
extension, un `.res`/`.in` orphelin font échouer `test_rangement`. Variables : `DECA_DELAI` (10 s par
commande, ×6 pour `ima` en `perf`), `DECA_FILTRE` (rempli par `test-deca.sh`).

## Écrire un test `.deca`
- Emplacement : `src/test/deca/<etape>/<valid|invalid>/unprovided/<theme>/nom-explicite.deca`.
- En-tête imposé ([Tests] §3.2 p.153, contrôlé par `ci/entete.py`). Pour un `invalid`, le poly
  recommande d'annoncer la ligne et la règle, sur des lignes à part, pour qu'un script puisse comparer
  à la sortie `fichier.deca:L:C: message` du compilateur :
  ```
  // Description:
  //    ce que le programme teste (une ligne ou deux)
  //
  // Resultats:
  //    Erreur contextuelle            (ou : Erreur syntaxique, Erreur à l'exécution)
  //    Ligne 12 : message attendu (règle 3.28)
  //
  // Historique:
  //    cree le JJ/MM/AAAA
  ```
  `valid` : « Pas d'erreur » (syntax, context) ou la sortie attendue (codegen). La ligne compte
  l'en-tête. Règles : numéros « (3.28) » du poly [SyntaxeContextuelle] p.73-96 (les 1.x, 2.x et
  beaucoup de 3.x concernent les classes : hors du langage sans objet). Messages contextuels déjà
  utilisés par l'équipe, avec leur règle : `docs/liste_erreurs.txt` (à compléter quand on en ajoute un).
- Un test = **une** erreur ou **un** comportement ; nom qui dit ce qu'il teste.
- `codegen/valid` : toujours un `NOM.res` (sortie exacte, retour final compris), sinon le test est ignoré.
  Format des sorties à ne pas deviner : `print` d'un flottant et `printx` (hexadécimal) suivent
  [Semantique] p.100 (`poly.py page 100`) ; en cas de doute, écrire le test sans `.res` et le signaler.
- `codegen/invalid` : erreurs à l'exécution (division par zéro, débordement, lecture invalide, pile
  pleine) : liste dans [Semantique] §11 p.101 (`poly.py page 101`).
- Agent `auteur-tests-deca` pour en écrire une série à partir des règles du poly.

## Audit de la base (sans rien lancer)
`python3 -I .claude/deca/audit_tests.py [--detail] [--regles]` : nombre de tests par étape, provenance
et thème ; en-têtes incomplets ; `invalid` sans « Ligne N » (ou N faux) ; `context/invalid` sans
règle ; `codegen/valid` sans `.res` ; doublons ; avec `--regles`, règles du poly qu'aucun test ne cite.
Sortie courte : on peut la lire dans la session principale. À lancer avant et après une série de tests.

## JUnit (`src/test/java/fr/ensimag/deca/…`)
JUnit 5 (Jupiter, `junit-jupiter-params`) + Mockito. Même paquet que la classe testée. Surefire ne
lance que les classes nommées `Test*`, `*Test`, `*Tests`, `*TestCase` : les `ManualTest*` du squelette
(`ManualTestLex`, `ManualTestSynt`, `ManualTestContext`…) ne sont **pas** des tests JUnit, ce sont
les programmes `main` appelés par les lanceurs. Exemples à imiter : `context/TestPlusPlain.java`,
`TestPlusAdvanced.java` (Mockito), `tools/SymbolTest.java`. JUnit sert aux unités qu'un `.deca` teste
mal : environnements, `Type.sameType`, sous-typage, `SymbolTable`, allocation de registres.

## Scripts des enseignants (ne pas modifier)
`src/test/script/basic-{lex,synt,context,gencode,decac}.sh`, `common-tests.sh`, `jacoco-report.sh`,
`launchers/test_{lex,synt,context}`. Ils doivent continuer à passer : la CI les lance.

## CI GitLab (`.gitlab-ci.yml`, `ci/`)
- Job `tests` : `python3 ci/suite.py` → compilation, JUnit, scripts `basic-*.sh`, `ManualTestSymbol`,
  `common-tests.sh`, programmes Deca, couverture JaCoCo (`ci/jacoco.py`, sans toucher au `pom.xml`,
  par groupe provided / unprovided / JUnit / scripts et par étape). Code 1 : ne compile pas (rouge) ;
  code 2 : des tests échouent (orange, `allow_failure`), ce qui garde les métriques comme référence.
- Chaque job écrit `metrics/<nom>.json` ; `ci/dashboard.py`, `history.py`, `regressions.py`,
  `discord.py` les relisent (webhooks Discord en variables CI masquées).
- `ci/` a été « vibe-codé » pour un autre projet (C++) : voir l'avertissement de `ci/README.md`,
  vérifier toute supposition (chemins, branches) avant de s'y fier.

### Direction décidée le 18/12 (à suivre)
Les scripts `.sh` (`test-deca.sh`, futur `perf-deca.sh`) sont **l'interface de test de l'équipe** ;
la CI se contente de les appeler et de lire ce qu'ils produisent. Elle ne garde pour elle que ce qui
ne sert qu'à elle (graphes, Discord, historique, régressions). Le second oracle
`ci/deca_runner.py` (et la partie en double de `ci/entete.py`) doit disparaître : remplacer l'étape
« programmes Deca » de `suite.py` par `./test-deca.sh -- --junitxml=target/pytest-deca.xml`,
avec un statut détaillé par test (`record_property`) relu depuis le XML, et produire le même
`metrics/deca.json`. La décompilation idempotente, les cycles `ima -s` et la vérification de la
ligne d'erreur viendront dans des scripts dédiés quand ces options seront implémentées.
Questions restées ouvertes ce jour-là (couverture des lanceurs, provided/unprovided séparés,
`perf-deca.sh`, branche de travail) : les reposer à l'utilisateur avant d'implémenter.

## Documentation de validation (rendu final)
Contenu exigé ([Tests] §3.3 p.153) : types de tests par étape (unitaires, système…), organisation,
objectifs et comment ils sont atteints ; scripts et comment tout lancer ; gestion des risques et des
rendus ([Tests] §2) ; résultats JaCoCo ([Jacoco] p.155) ; méthodes de validation autres que le test.
Écrite pour qu'on puisse **reproduire et continuer** la validation, pas comme un journal de bord ; ne
pas recopier les tests. Le document « impacts énergétiques » ([A-Rendre] p.26-27) demande aussi le coût
de la validation (temps CPU des tests, cycles `ima`) : le relever **dès maintenant** dans la CI
(`metrics/`), sinon les données manqueront en fin de projet.

