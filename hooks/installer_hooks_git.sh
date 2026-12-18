#!/bin/sh
# Installe le hook git commit-msg (pas de Co-Authored-By ni de mention de Claude) dans le dépôt
# racine et ses sous-modules (projet/, .claude/), ou dans les dépôts donnés en argument.
# Lien symbolique : il suit les mises à jour de .claude. N'écrase jamais un hook existant.
set -eu
ICI=$(cd "$(dirname "$0")" && pwd)
RACINE=$(dirname "$(dirname "$ICI")")
[ $# -gt 0 ] || set -- "$RACINE" "$RACINE/projet" "$RACINE/.claude"
for d in "$@"; do
  [ -d "$d" ] || continue
  dir=$(git -C "$d" rev-parse --path-format=absolute --git-path hooks 2>/dev/null) || { echo "  [--] $d : pas un dépôt git"; continue; }
  mkdir -p "$dir"
  cible="$dir/commit-msg"
  if [ -L "$cible" ] && [ "$(readlink "$cible")" = "$ICI/git/commit-msg" ]; then echo "  [ok] $d : déjà installé"
  elif [ -e "$cible" ]; then echo "  [!!] $d : un commit-msg existe déjà ($cible), non remplacé"
  else ln -s "$ICI/git/commit-msg" "$cible"; echo "  [ok] $d : installé"; fi
done
