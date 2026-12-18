#!/bin/sh
# Installe les hooks git de hooks/git/ (commit-msg : pas de ligne de co-auteur ni de mention de
# Claude ; pre-push : aucun push depuis un travail de la pile) dans le dépôt racine et ses
# sous-modules (projet/, .claude/), ou dans les dépôts donnés en argument.
# Liens symboliques : ils suivent les mises à jour de .claude. N'écrase jamais un hook existant.
set -eu
ICI=$(cd "$(dirname "$0")" && pwd)
RACINE=$(dirname "$(dirname "$ICI")")
[ $# -gt 0 ] || set -- "$RACINE" "$RACINE/projet" "$RACINE/.claude"
for d in "$@"; do
  [ -d "$d" ] || continue
  dir=$(git -C "$d" rev-parse --path-format=absolute --git-path hooks 2>/dev/null) || { echo "  [--] $d : pas un dépôt git"; continue; }
  mkdir -p "$dir"
  for h in commit-msg pre-push; do
    cible="$dir/$h"
    if [ -L "$cible" ] && [ "$(readlink "$cible")" = "$ICI/git/$h" ]; then echo "  [ok] $d : $h déjà installé"
    elif [ -e "$cible" ]; then echo "  [!!] $d : un $h existe déjà ($cible), non remplacé"
    else ln -s "$ICI/git/$h" "$cible"; echo "  [ok] $d : $h installé"; fi
  done
done
