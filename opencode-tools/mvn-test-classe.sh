#!/bin/sh
# Lance UNE classe de test JUnit du compilateur Deca (projet/), pour les workers OpenCode :
#   .claude/opencode-tools/mvn-test-classe.sh Classe            (ou Classe#methode)
# Le nom est vérifié pour qu'aucune option Maven ne puisse passer par l'argument.
set -eu
[ $# -eq 1 ] || { echo "usage : $0 Classe[#methode]" >&2; exit 2; }
case "$1" in
  ''|-*|*[!A-Za-z0-9_.#]*) echo "nom de classe refusé : « $1 » (lettres, chiffres, _ . # seulement)" >&2; exit 2 ;;
esac
RACINE=$(cd "$(dirname "$0")/../.." && pwd)
exec mvn -q -B -o -f "$RACINE/projet/pom.xml" test -Dtest="$1"
