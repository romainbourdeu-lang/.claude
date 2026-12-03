#!/usr/bin/env python3
"""Barre d'état de Claude Code pour le projet (script local : aucun token consommé).

  5 h 42 % → 21:30 · semaine 18 % · contexte 85k/200k · pile 2 en cours · Opus 5.5

Relève aussi la conso : une ligne datée dans .claude/conso/releve.jsonl à chaque changement
des pourcentages de quota (lu par .claude/conso/bilan.py).
"""
import json
import os
import sys
import time
from pathlib import Path

ICI = Path(__file__).resolve().parent
RELEVE = ICI / "releve.jsonl"
DERNIER = ICI / "dernier.json"
TRAVAUX = ICI.parent / "pile" / "travaux"
GRIS, JAUNE, ROUGE, FIN = "\033[2m", "\033[33m", "\033[31m", "\033[0m"


def couleur(pct, txt):
    if pct is None:
        return txt
    return (ROUGE if pct >= 90 else JAUNE if pct >= 70 else "") + txt + (FIN if pct >= 70 else "")


def heure(epoch):
    try:
        e = float(epoch)
        if e > 1e12:  # millisecondes
            e /= 1000
        lt = time.localtime(e)
        return time.strftime("%H:%M" if time.strftime("%d", lt) == time.strftime("%d") else "%a %H:%M", lt)
    except (TypeError, ValueError):
        return "?"


def pile_en_cours():
    if not TRAVAUX.is_dir():
        return 0, 0
    actifs = quota = 0
    for d in sorted(TRAVAUX.iterdir())[-60:]:
        try:
            e = (d / "etat").read_text().strip()
        except OSError:
            continue
        actifs += e in ("en-cours", "en-attente", "quota")
        quota += e == "quota"
    return actifs, quota


def relever(entree, h5, h7, ctx, r5=None, r7=None):
    cle = [h5, h7]
    try:
        if json.loads(DERNIER.read_text()) == cle:
            return
    except (OSError, ValueError):
        pass
    DERNIER.write_text(json.dumps(cle))
    with open(RELEVE, "a") as f:
        f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "session": entree.get("session_id"),
                            "h5": h5, "h7": h7, "r5": r5, "r7": r7, "contexte": ctx,
                            "cout_session": (entree.get("cost") or {}).get("total_cost_usd")}) + "\n")


def main():
    try:
        entree = json.load(sys.stdin)
    except ValueError:
        entree = {}
    morceaux = []
    rl = entree.get("rate_limits") or {}
    h5 = h7 = None
    if rl.get("five_hour"):
        h5 = rl["five_hour"].get("used_percentage")
        morceaux.append(couleur(h5, f"5 h {h5:.0f} % → {heure(rl['five_hour'].get('resets_at'))}" if h5 is not None else "5 h ?"))
    if rl.get("seven_day"):
        h7 = rl["seven_day"].get("used_percentage")
        morceaux.append(couleur(h7, f"semaine {h7:.0f} %" if h7 is not None else "semaine ?"))
    cw = entree.get("context_window") or {}
    u = cw.get("current_usage") or {}
    ctx = None
    if u:
        ctx = (u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
        plafond = int(os.environ.get("CLAUDE_CODE_AUTO_COMPACT_WINDOW") or cw.get("context_window_size") or 200000)
        morceaux.append(couleur(100 * ctx / plafond, f"contexte {ctx // 1000}k/{plafond // 1000}k"))
    actifs, quota = pile_en_cours()
    if actifs:
        morceaux.append(f"pile {actifs} en cours" + (f" ({quota} en pause quota)" if quota else ""))
    modele = (entree.get("model") or {}).get("display_name")
    if modele:
        morceaux.append(GRIS + modele + FIN)
    print(" · ".join(morceaux) or "Claude")
    if h5 is not None or h7 is not None:
        try:
            relever(entree, h5, h7, ctx, (rl.get("five_hour") or {}).get("resets_at"),
                    (rl.get("seven_day") or {}).get("resets_at"))
        except OSError:
            pass


if __name__ == "__main__":
    main()
