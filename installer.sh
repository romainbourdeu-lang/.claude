#!/bin/sh
# Installe la boîte à outils .claude dans le projet qui la contient.
#   À lancer depuis n'importe où : <projet>/.claude/installer.sh [--sans-exemples]
#   --sans-exemples   retire les agents et skills propres à Conv'IA (projet d'origine)
# Relançable sans risque : rien d'existant n'est écrasé.
set -eu

ICI=$(cd "$(dirname "$0")" && pwd)
PROJET=$(dirname "$ICI")
cd "$ICI"

ok()     { printf '  [ok] %s\n' "$1"; }
manque() { printf '  [--] %s\n' "$1"; }
alerte() { printf '  [!!] %s\n' "$1"; }

echo "Projet : $PROJET"

# 1. Outils nécessaires ou utiles
echo "Outils :"
if ! command -v python3 >/dev/null 2>&1; then
  alerte "python3 introuvable : il est indispensable (3.10 ou plus)."; exit 1
fi
if python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))'; then
  ok "python3 $(python3 -c 'import platform; print(platform.python_version())')"
else
  alerte "python3 trop ancien : il faut 3.10 ou plus."; exit 1
fi
command -v claude >/dev/null 2>&1 && ok "claude (Claude Code)" || alerte "claude introuvable : installe Claude Code."
command -v git >/dev/null 2>&1 && ok "git" || alerte "git introuvable."
command -v tmux >/dev/null 2>&1 && ok "tmux (reprise automatique après quota)" \
  || manque "tmux absent : lancer.sh et la reprise automatique après quota ne marcheront pas."
command -v opencode >/dev/null 2>&1 && ok "opencode (workers gratuits « ow »)" \
  || manque "opencode absent : « ow » et les workers gratuits ne marcheront pas (https://opencode.ai)."
command -v rtk >/dev/null 2>&1 && ok "rtk (sorties de commandes compactes)" \
  || manque "rtk absent : facultatif (réduit la taille des sorties de commandes)."

# 2. Environnement Python des outils Gemini
echo "Environnement Python :"
if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi
.venv/bin/python -m pip install -q --upgrade pip >/dev/null
.venv/bin/python -m pip install -q -r requirements.txt
ok ".claude/.venv prêt"

# 3. Scripts exécutables
chmod +x lancer.sh installer.sh pile/pile opencode-tools/ow hooks/installer_hooks_git.sh hooks/git/commit-msg

# 4. Réglages propres au projet (jamais écrasés)
echo "Réglages du projet :"
for f in fichiers-interdits fichiers-proteges acces-bloques; do
  if [ -f "$f.txt" ]; then ok "$f.txt existe déjà"
  else cp "$f.exemple.txt" "$f.txt"; ok "$f.txt créé : à adapter"; fi
done
if [ -f "$PROJET/AGENTS.md" ]; then ok "AGENTS.md existe déjà"
else cp modeles/AGENTS.md "$PROJET/AGENTS.md"; ok "AGENTS.md créé à la racine du projet : à compléter"; fi
if [ -f "$PROJET/CLAUDE.md" ]; then
  manque "CLAUDE.md existe déjà : ajoute-lui les sections de .claude/modeles/CLAUDE.md (routage, pile)."
else
  cp modeles/CLAUDE.md "$PROJET/CLAUDE.md"; ok "CLAUDE.md créé à la racine du projet : à compléter"
fi

# 5. Configuration des workers OpenCode
if command -v opencode >/dev/null 2>&1; then
  python3 -I opencode-tools/gen_config.py >/dev/null && ok "opencode.json généré à la racine du projet"
fi

# 5 bis. Hook git commit-msg : ni Co-Authored-By ni mention de Claude dans les commits
echo "Hook git commit-msg :"
sh hooks/installer_hooks_git.sh

# 6. Clé Gemini (jamais lue ni affichée ici)
echo "Clé Gemini :"
if [ -n "${GEMINI_API_KEY:-}" ] || [ -s "$HOME/.config/gemini/api_key" ]; then
  ok "clé trouvée"
else
  manque "aucune clé : crée-la sur https://aistudio.google.com/apikey, puis :"
  echo "         mkdir -p ~/.config/gemini && (umask 077; cat > ~/.config/gemini/api_key)"
  echo "         (colle la clé, Entrée, puis Ctrl+D)"
fi

# 7. Exemples propres à Conv'IA
if [ "${1:-}" = "--sans-exemples" ]; then
  for a in auteur-personnages juge-conversation; do rm -f "agents/$a.md"; done
  for s in banc captures essai-conversation images-zimage journal-de-plan livraison llm-local personnage prompt-llm; do
    rm -rf "skills/$s"
  done
  ok "agents et skills propres à Conv'IA retirés"
fi

# 8. Le dossier .claude ne doit pas être suivi par le dépôt du projet
if git -C "$PROJET" rev-parse --is-inside-work-tree >/dev/null 2>&1 \
   && ! git -C "$PROJET" check-ignore -q .claude 2>/dev/null; then
  manque "le dépôt du projet ne fait pas ignorer .claude/ : ajoute « .claude/ » à $PROJET/.gitignore."
fi

echo "Terminé. Pour travailler : $ICI/lancer.sh (ou simplement « claude » dans le projet)."
