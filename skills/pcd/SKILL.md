---
name: pcd
description: "Travailler avec PCD, le serveur d'interface-perso : lire son état, installer une version, et ce qui y est interdit sans l'accord de Romain. À charger avant toute commande ssh vers pcd."
allowed-tools: Bash(outils/claude/pcd-etat.sh)
---

# PCD

**Lire `docs/pcd.md` avant toute action** : il fait foi pour l'état, les commandes et les conditions.

- État en une fois, lecture seule : `outils/claude/pcd-etat.sh` (ou l'agent `verif-pcd`).
- Depuis WSL, passer par `ssh.exe pcd '…'` : la clé est dans l'agent de Windows et le `ssh` de Linux ne connaît pas
  l'hôte. Ajouter `-o BatchMode=yes` pour ne jamais attendre une saisie.
- « Permission denied » et `ssh-add.exe -l` vide : les clés sont verrouillées. Demander à Romain de les déverrouiller,
  ne jamais prendre un autre fichier de clé.
- Pas de développement, d'agents ni de tests là-bas : machine modeste, qui sert tous les jours.

## Jamais sans l'accord de Romain, donné pour cette fois
`docker compose down -v`, suppression de volumes, `manage.py exemples` (avec ou sans option), `acces --couper`,
changer `CLE_SECRETE` ou `ADRESSE`, rendre des droits d'administrateur, ouvrir ou fermer les données, redémarrer la
machine, installer un paquet. Le hook `garde_interface.py` demande confirmation, et refuse dans la pile. Il ne voit que
les commandes écrites en clair : la règle vaut aussi pour le reste.

## Installer une version
1. Romain est d'accord **pour cette version**. Le commit est sur `main`, CI verte.
2. Migrations : les essayer d'abord ici sur une base créée avec l'ancienne version
   (`git worktree add <dossier> <ancien commit>`, `ESSAI_DEPOT=<dossier> outils/claude/essai.sh lancer`, `exemples`,
   puis `lancer` sans `ESSAI_DEPOT`).
3. Suivre « Installer une version » de `docs/pcd.md`, en notant le commit de départ pour pouvoir revenir.
4. Vérifier avec `outils/claude/pcd-etat.sh`, puis mettre à jour la version notée dans `README.md` et `docs/pcd.md`.
5. Rappeler à Romain de couper les droits d'administrateur s'ils ont été rendus.
