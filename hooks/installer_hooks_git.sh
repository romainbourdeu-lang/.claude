#!/bin/sh
# Installe hooks/git/pre-push dans le dépôt du projet et dans le sous-module .claude, ou dans les
# dépôts donnés en argument. Lien symbolique : il suit les mises à jour de .claude.
# N'écrase jamais un hook existant.
set -eu
ICI=$(cd "$(dirname "$0")" && pwd)
PROJET=$(dirname "$(dirname "$ICI")")
[ $# -gt 0 ] || set -- "$PROJET" "$PROJET/.claude"
for d in "$@"; do
  dir=$(git -C "$d" rev-parse --path-format=absolute --git-path hooks 2>/dev/null) \
    || { echo "  [--] $d : pas un dépôt git"; continue; }
  mkdir -p "$dir"
  cible="$dir/pre-push"
  if [ -L "$cible" ] && [ "$(readlink "$cible")" = "$ICI/git/pre-push" ]; then echo "  [ok] $d : pre-push déjà installé"
  elif [ -e "$cible" ] || [ -L "$cible" ]; then echo "  [!!] $d : un pre-push existe déjà ($cible), non remplacé"
  else ln -s "$ICI/git/pre-push" "$cible"; echo "  [ok] $d : pre-push installé"; fi
done
