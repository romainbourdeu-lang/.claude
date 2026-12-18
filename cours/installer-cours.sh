#!/bin/sh
# Prépare un projet « résumés de cours en LaTeX » : dossiers, outils, modèle LaTeX, venv.
#   <projet>/.claude/cours/installer-cours.sh [--sans-venv]
# À lancer après .claude/installer.sh. Relançable : rien d'existant n'est écrasé.
set -eu
ICI=$(cd "$(dirname "$0")" && pwd)
PROJET=$(dirname "$(dirname "$ICI")")
cd "$PROJET"
ok()     { printf '  [ok] %s\n' "$1"; }
manque() { printf '  [--] %s\n' "$1"; }
copie()  { if [ -e "$2" ]; then ok "$2 existe déjà"; else cp "$1" "$2"; ok "$2 créé"; fi; }
# Scripts : lien vers .claude/cours/outils (une seule version, mise à jour avec .claude).
lien()   { if [ -e "$2" ] || [ -L "$2" ]; then ok "$2 existe déjà"; else ln -s "../.claude/cours/outils/$(basename "$1")" "$2"; ok "$2 → .claude/cours/outils"; fi; }

echo "Projet de cours : $PROJET"
echo "Dossiers :"
for d in sources/diapos sources/videos sources/audio sources/polycopie sources/divers \
         travail/diapos travail/texte travail/poly transcriptions resumes/commun outils pdf; do
  mkdir -p "$d"
done
ok "sources/ travail/ transcriptions/ resumes/ outils/ pdf/"

echo "Outils :"
for f in "$ICI"/outils/*.py "$ICI"/outils/*.sh "$ICI"/outils/requirements.txt; do
  lien "$f" "outils/$(basename "$f")"
done
chmod +x "$ICI"/outils/*.sh "$ICI"/outils/*.py
[ -e outils/vocabulaire.txt ] || { echo "Noms propres et termes du cours, séparés par des virgules." > outils/vocabulaire.txt; ok "outils/vocabulaire.txt créé : à remplir (aide Whisper)"; }
copie "$ICI/modele/consigne-resume.md" outils/consigne-resume.md
copie "$ICI/modele/consigne-synthese.md" outils/consigne-synthese.md

echo "Modèle LaTeX :"
for f in "$ICI"/modele/commun/*; do copie "$f" "resumes/commun/$(basename "$f")"; done
copie "$ICI/modele/Makefile" Makefile
[ -d resumes/01-exemple ] || ls resumes/[0-9]* >/dev/null 2>&1 \
  || { cp -r "$ICI/modele/01-exemple" resumes/; ok "resumes/01-exemple créé (à supprimer après le premier vrai résumé)"; }

echo "Outils système :"
for c in latexmk pdflatex makeglossaries pdftotext pdftoppm curl ffmpeg; do
  command -v "$c" >/dev/null 2>&1 && ok "$c" || manque "$c absent"
done
command -v nvidia-smi >/dev/null 2>&1 && ok "GPU NVIDIA (transcription rapide)" \
  || manque "pas de GPU NVIDIA : transcription sur CPU (modèle medium, lente)"

if [ "${1:-}" != "--sans-venv" ]; then
  echo "Environnement outils/.venv (faster-whisper, markdownify) :"
  [ -x outils/.venv/bin/python ] || python3 -m venv outils/.venv
  outils/.venv/bin/python -m pip install -q -r outils/requirements.txt && ok "outils/.venv prêt"
fi
echo "Ensuite : remplir CLAUDE.md, outils/consigne-resume.md (et consigne-synthese.md), outils/vocabulaire.txt ; voir le skill ingestion-cours."
