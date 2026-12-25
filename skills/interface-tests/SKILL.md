---
name: interface-tests
description: "Lancer les tests d'interface-perso (serveur Django dans Docker, écran avec node --test et tsc), vérifier les migrations, et éviter les pièges connus. À charger avant de lancer, d'écrire ou de déboguer un test."
allowed-tools: Bash(outils/claude/essai.sh *), Bash(npm --prefix web *)
---

# Tests

`outils/claude/essai.sh` lance tout dans un projet Docker à part (`interface-essai`), avec des valeurs jetables :
il ne lit pas `.env` et ne touche pas aux données de l'installation locale.

| But | Commande |
|---|---|
| Tout le serveur | `outils/claude/essai.sh tests` |
| Un module, une classe, un test | `outils/claude/essai.sh tests modules.mails[.tests.Classe[.test_x]]` |
| Migrations manquantes | `outils/claude/essai.sh migrations` |
| Écran : tests | `npm --prefix web test` |
| Écran : types et compilation | `npm --prefix web run build` |
| Première fois, ou `package-lock.json` changé | `npm --prefix web ci` |

- La sortie complète va dans un journal, dont le chemin est affiché : le lire avec `rtk grep` ou `tail`, pas en entier.
- Construire l'image lance déjà les tests de l'écran : un échec à la construction vient souvent de là.
- Un seul lancement à la fois : un verrou fait attendre le suivant. Suite complète en arrière-plan :
  `.claude/pile/pile ajouter --cmd --nom tests "outils/claude/essai.sh tests"`, puis un seul `pile attendre`.
- Après un échec, relancer seulement les tests qui ont échoué ; la suite complète une fois, à la fin.

## Écrire un test
- Dans `tests.py` du module (ou `web/tests/*.test.js`), sur le modèle du voisin.
- Aucun appel au vrai réseau : remplacer la fonction qui sort.
- Un test qui lance un fil doit fermer sa connexion, sinon la base de test reste ouverte et la suite bloque.
- Dates : fuseau `Europe/Paris`, passage de minuit et changement d'heure.
- Ne jamais sauter, désactiver ni affaiblir un test pour le faire passer.

La CI refait tout sur chaque pull request : `gh pr checks <n°>`.
