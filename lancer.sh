#!/bin/sh
# Ouvre (ou retrouve) la session Claude du projet dans tmux, pour la reprise automatique
# après un quota atteint (hook .claude/hooks/reprise_quota.py).
#   .claude/lancer.sh            nouvelle session Claude (ou retour dans celle qui tourne)
#   .claude/lancer.sh -c         reprendre la dernière conversation (claude --continue)
# Se détacher sans rien arrêter : Ctrl+b puis d.  Revenir : relancer ce script.
cd "$(dirname "$0")/.." || exit 1
# Nom de la session tmux : celui du dossier du projet (lettres, chiffres, - et _).
NOM=$(basename "$PWD" | tr -c 'A-Za-z0-9_-' '-' | sed 's/-*$//')
if tmux has-session -t "$NOM" 2>/dev/null; then
  exec tmux attach -t "$NOM"
fi
exec tmux -f "$PWD/.claude/tmux.conf" new-session -s "$NOM" "claude $*; exec \$SHELL"
