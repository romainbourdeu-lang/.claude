#!/usr/bin/env python3
"""Hook StopFailure : quand la session s'arrête sur le quota d'utilisation, programme sa reprise.

Si la session tourne dans tmux, un processus détaché attend l'heure de reprise (+ 2 min),
puis tape le message de reprise dans le même panneau tmux. Il ne fait rien si :
  - l'erreur n'est pas un quota ;
  - la session n'est pas dans tmux (pas de TMUX_PANE) ;
  - c'est un agent lancé par la pile (PILE_TRAVAIL : la pile gère ses reprises elle-même) ;
  - le modèle a déjà répondu entre-temps (l'utilisateur a relancé à la main) ; un /compact ne compte pas.

Journal : .claude/hooks/reprise-quota.log
"""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ICI = Path(__file__).resolve().parent
JOURNAL = ICI / "reprise-quota.log"
MARGE = int(os.environ.get("REPRISE_QUOTA_MARGE", "120"))  # secondes après l'heure de reprise annoncée
MESSAGE = ("Le quota d'utilisation est revenu. Reprends exactement là où tu t'es arrêté "
           "(ce message a été envoyé automatiquement).")


def noter(txt):
    with open(JOURNAL, "a") as f:
        f.write(f"{time.strftime('%d/%m %H:%M:%S')}  {txt}\n")


def heure_reprise(entree):
    """Epoch de fin de quota, ou None si l'arrêt n'est pas dû au quota."""
    texte = json.dumps(entree, ensure_ascii=False)
    quota = (entree.get("error") in ("rate_limit", "billing_error")
             or re.search(r"hit your .{0,30}limit|usage limit|out of usage credits", texte, re.I))
    if not quota:
        return None
    details = entree.get("error_details") or {}
    rl = details.get("rate_limits") if isinstance(details, dict) else None
    if isinstance(rl, dict) and isinstance(rl.get("resets_at"), (int, float)):
        return float(rl["resets_at"])
    m = re.search(r"resets (?:at )?(\d{1,2})(?::(\d\d))?\s*(am|pm)?", texte, re.I)
    if not m:
        return time.time() + 30 * 60
    h, mn, ap = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").lower()
    if ap == "pm" and h != 12: h += 12
    if ap == "am" and h == 12: h = 0
    lt = time.localtime()
    cible = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, h, mn, 0, 0, 0, -1))
    return cible if cible > time.time() - 60 else cible + 86400


def programmer():
    try:
        entree = json.load(sys.stdin)
    except ValueError:
        return
    if os.environ.get("PILE_TRAVAIL") or os.environ.get("CONVIA_PILE"):  # CONVIA_PILE : ancien nom
        return
    reprise = heure_reprise(entree)
    if reprise is None:
        return
    panneau = os.environ.get("TMUX_PANE")
    if not panneau:
        noter(f"quota atteint (reprise {time.strftime('%H:%M', time.localtime(reprise))}) mais session hors tmux : rien de programmé")
        return
    # Un seul réveil par panneau : on garde le plus tardif.
    marque = ICI / f"reprise-{panneau.strip('%')}.json"
    try:
        ancien = json.loads(marque.read_text())
        os.kill(ancien["pid"], 0)
        if ancien["cible"] >= reprise:
            return
        os.kill(ancien["pid"], 15)
    except (OSError, ValueError, KeyError):
        pass
    transcript = entree.get("transcript_path") or ""
    p = subprocess.Popen([sys.executable, "-I", __file__, "_attendre", panneau, str(reprise), transcript],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
    marque.write_text(json.dumps({"pid": p.pid, "cible": reprise}))
    noter(f"quota atteint : reprise programmée vers {time.strftime('%d/%m %H:%M', time.localtime(reprise + MARGE))} (tmux {panneau})")


def a_repris(transcript, depuis):
    """Vrai si le modèle a répondu normalement après l'erreur de quota (l'utilisateur a relancé lui-même).
    Un /compact, une notification de tâche ou un message encore bloqué par le quota ne comptent pas."""
    try:
        with open(transcript, "rb") as f:
            f.seek(depuis)
            lignes = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return False
    for l in lignes:
        try:
            e = json.loads(l)
        except ValueError:
            continue
        if e.get("type") == "assistant" and not e.get("error") and not e.get("isApiErrorMessage"):
            return True
    return False


def attendre(panneau, reprise, transcript):
    # La session écrit encore quelques lignes juste après l'erreur : on prend la référence plus tard.
    time.sleep(20)
    try:
        depuis = os.path.getsize(transcript)
    except OSError:
        depuis = None
    while time.time() < reprise + MARGE:
        time.sleep(30)
    if depuis is not None and a_repris(transcript, depuis):
        noter(f"reprise annulée : la conversation a déjà repris (tmux {panneau})")
        return
    if subprocess.run(["tmux", "has-session", "-t", panneau], capture_output=True).returncode != 0:
        noter(f"reprise annulée : panneau tmux {panneau} fermé")
        return
    subprocess.run(["tmux", "send-keys", "-t", panneau, "-l", MESSAGE])
    time.sleep(1)
    subprocess.run(["tmux", "send-keys", "-t", panneau, "Enter"])
    noter(f"message de reprise envoyé (tmux {panneau})")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "_attendre":
        attendre(sys.argv[2], float(sys.argv[3]), sys.argv[4])
    else:
        programmer()
