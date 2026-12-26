---
name: pcd
description: "Travailler avec PCD, le serveur d'interface-perso : lire son état, installer une version, et ce qui y est interdit sans l'accord de Romain. À charger avant toute commande ssh vers pcd."
allowed-tools: Bash(outils/claude/pcd-etat.sh)
---

# PCD

**Lire `docs/pcd.md` avant toute action** : il fait foi pour l'état, les commandes et les conditions.

- Une version s'installe **depuis une session qui tourne sur PCD** (compte `claude`) : `sudo pcd-maj <commit complet>`.
  Une session ailleurs n'installe rien.
- Sur PCD, le compte `claude` n'a comme administrateur que `pcd-maj` et `pcd-lire` (`etat`, `journal`).
- État, lecture seule : `outils/claude/pcd-etat.sh` (ou l'agent `verif-pcd`).
- Pas de développement, d'agents ni de tests là-bas : machine modeste, qui sert tous les jours.

## Jamais sans l'accord de Romain, donné pour cette fois
`docker compose down -v`, suppression de volumes, `manage.py exemples` (avec ou sans option), `acces --couper`,
changer `CLE_SECRETE` ou `ADRESSE`, rendre des droits d'administrateur, ouvrir ou fermer les données, redémarrer la
machine, installer un paquet. Le hook `garde_interface.py` demande confirmation, et refuse dans la pile. Il ne voit que
les commandes écrites en clair : la règle vaut aussi pour le reste.

## Installer une version
1. Romain est d'accord **pour cette version**. Le commit est sur `main` (ou une branche à essayer), CI verte.
2. Migrations : les essayer d'abord hors de PCD sur une base créée avec l'ancienne version
   (`git worktree add <dossier> <ancien commit>`, `ESSAI_DEPOT=<dossier> outils/claude/essai.sh lancer`, `exemples`,
   puis `lancer` sans `ESSAI_DEPOT`).
3. Sur PCD : `sudo pcd-maj <commit complet>`. En cas d'échec il revient seul à la version d'avant.
4. Vérifier avec `sudo pcd-lire etat`.
5. Si `compose.yaml`, `pcd/acces/` ou `pcd/etat/` ont changé, c'est à Romain (`docs/pcd.md`).
