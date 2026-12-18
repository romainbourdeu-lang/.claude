#!/usr/bin/env bash
# Pose dans la pile toute la chaîne d'un résumé de thème, en une commande :
#   rédaction → relecture du fond (--apres) → corrections (le rédacteur lit le rapport du
#   relecteur) → relecture visuelle des pages à risque.
#
# Usage : outils/poser_theme.sh NN-theme "Sources : …" ["Renvois utiles : … Exemples attendus : …"]
#           [--depuis relecture|corrections|visuel]   reprendre la chaîne à une étape
#           [--apres ID]                              attendre d'abord un autre travail
#           [--essai]                                 affiche les travaux sans rien poser
#
# Exemple :
#   outils/poser_theme.sh 05-etape-C "Sources : travail/diapos/05-etape-C.txt, transcriptions/05-etape-C.txt, poly [Gencode] p.207-224" \
#       "Renvois utiles : sec-poly-gencode. Exemples attendus : code IMA d'une affectation, d'un if."
# Puis UN SEUL « .claude/pile/pile attendre <dernier ID> » en arrière-plan.
set -euo pipefail

PILE=".claude/pile/pile"
[ -x "$PILE" ] || { echo "Lancer depuis la racine du projet ($PILE introuvable)." >&2; exit 2; }

depuis="redaction"; apres=""; essai=0; n_essai=0; pos=()
while [ $# -gt 0 ]; do
    case "$1" in
        --depuis) depuis="$2"; shift 2 ;;
        --apres)  apres="$2"; shift 2 ;;
        --essai)  essai=1; shift ;;
        -h|--help) sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) pos+=("$1"); shift ;;
    esac
done
[ ${#pos[@]} -ge 2 ] || { echo "Usage : $0 NN-theme \"Sources : …\" [\"Renvois … Exemples …\"]" >&2; exit 2; }
theme="${pos[0]}"; sources="${pos[1]}"; extra="${pos[2]:-}"
tex="resumes/$theme/$theme.tex"
num="${theme%%-*}"
case "$depuis" in redaction|relecture|corrections|visuel) ;; *) echo "--depuis : redaction, relecture, corrections ou visuel" >&2; exit 2 ;; esac
[ "$depuis" = redaction ] || [ -f "$tex" ] || { echo "$tex n'existe pas : impossible de reprendre à « $depuis »." >&2; exit 2; }

VERIFS="Vérifications avant de rendre : python3 -I outils/verifier_latex.py $tex --pages-figures --apercu /tmp/apercu-$num (OK exigé, puis regarde avec Read TOUTES les pages listées « à regarder » et deux autres) ; python3 -I outils/verifier_vt.py $tex (0 erreur, approximatifs justifiés)."

poser() {   # poser NOM AGENT CONSIGNE  → affiche et mémorise l'ID
    local nom="$1" agent="$2" consigne="$3" opts=()
    [ -n "$apres" ] && opts+=(--apres "$apres")
    local ligne
    if [ $essai -eq 1 ]; then
        n_essai=$((n_essai + 1)); ligne="essai$n_essai  $agent $nom ${opts[*]}"
        printf '%s\n    %s\n' "$ligne" "${consigne//$'\n'/$'\n'    }"
        apres="essai$n_essai"; return
    fi
    ligne=$("$PILE" ajouter --agent "$agent" --nom "$nom" "${opts[@]}" "$consigne")
    echo "$ligne"
    apres="${ligne%% *}"
}

etapes="redaction relecture corrections visuel"
actif=0; relecteur=""
for e in $etapes; do
    [ "$e" = "$depuis" ] && actif=1
    [ $actif -eq 1 ] || continue
    case "$e" in
        redaction)
            poser "red-$theme" redacteur-resume \
"Suis outils/consigne-resume.md. Fichier : $tex. Thème : $theme. $sources. $extra
$VERIFS" ;;
        relecture)
            poser "fond-$theme" relecteur-fond \
"Relis $tex par rapport à ses sources. $sources.
Lance python3 -I outils/verifier_vt.py $tex --tout et compare chaque passage horodaté au paragraphe cité.
Rends une liste NUMÉROTÉE de corrections, chacune avec la ligne du .tex, le problème et la correction attendue ; classe-les en « fond » (oubli, contresens, affirmation absente des sources) et « forme ». Rien d'autre."
            relecteur="$apres" ;;
        corrections)
            src_rapport="${relecteur:-le dernier travail fond-$theme (.claude/pile/pile etat)}"
            poser "cor-$theme" redacteur-resume \
"Suis outils/consigne-resume.md. Corrige $tex selon le rapport du relecteur : lis-le avec « .claude/pile/pile rapport $src_rapport --complet ». Applique toutes les corrections de fond ; pour la forme, celles qui sont justes. Ne réécris pas ce qui n'est pas signalé. $sources.
$VERIFS
Rapport : pour chaque numéro du relecteur, « fait » ou « non fait : raison »." ;;
        visuel)
            poser "vis-$theme" verif-visuel \
"Lance python3 -I outils/verifier_latex.py $tex --pages-figures --apercu /tmp/apercu-$num, puis regarde les PNG /tmp/apercu-$num/$theme-*.png : TOUTES les pages listées « à regarder », la page 1 et la dernière. Signale débordements, tableaux coupés, schémas qui se chevauchent, titres seuls en bas de page." ;;
    esac
done
echo "Ensuite : $PILE attendre $apres   (une seule fois, en arrière-plan)"
