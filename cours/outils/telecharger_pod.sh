#!/usr/bin/env bash
# Télécharge vidéos (720p, sinon 360p) et audio (MP3) depuis une instance Pod (Esup-Pod),
# par exemple https://videos.univ-grenoble-alpes.fr.
# Usage : outils/telecharger_pod.sh <URL_POD> <liste.txt>   (depuis la racine du projet)
#   liste.txt : une ligne « nom-local  slug-de-la-video » (slug lu dans l'URL /video/<slug>/).
# Écrit sources/videos/<nom>.mp4 et sources/audio/<nom>.mp3 ; ce qui existe est sauté.
set -euo pipefail
POD=${1:?URL de l\'instance Pod}; LISTE=${2:?fichier liste}
mkdir -p sources/videos sources/audio
while read -r nom slug; do
  [ -z "${nom:-}" ] || [ "${nom:0:1}" = "#" ] && continue
  page=$(curl -sL "$POD/video/$slug/")
  fichiers=$(grep -oE 'value="videos/[^"]+"' <<<"$page" | cut -d'"' -f2 | sort -u)
  mp4=$(grep -E '720p\.mp4$' <<<"$fichiers" || grep -E '360p\.mp4$' <<<"$fichiers" | head -1)
  mp3=$(grep -E '\.mp3$' <<<"$fichiers" | head -1)
  echo ">> $nom : $(basename "${mp4:-?}") + $(basename "${mp3:-?}")"
  [ -s "sources/videos/$nom.mp4" ] || [ -z "$mp4" ] || curl -sL --fail -o "sources/videos/$nom.mp4" "$POD/media/$mp4"
  [ -s "sources/audio/$nom.mp3" ]  || [ -z "$mp3" ] || curl -sL --fail -o "sources/audio/$nom.mp3"  "$POD/media/$mp3"
done < "$LISTE"
echo FINI
