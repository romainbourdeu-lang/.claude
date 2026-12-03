"""Outils communs aux scripts Gemini (clé GEMINI_API_KEY, pas Antigravity).

- délai maximal par appel (aucun blocage) ;
- cascade de modèles : si l'un est saturé (504) ou hors quota (429), on passe au suivant ;
- « disjoncteur » : un modèle en échec est sauté pendant quelques minutes (fichier d'état) ;
- cache disque des réponses (même requête = aucun appel).
"""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ETAT = HERE / "cache" / "etat-modeles.json"
CACHE = HERE / "cache"

# Ordre : du meilleur au plus disponible. Surcharge : GEMINI_MODELS="m1,m2".
MODELES = [m.strip() for m in os.environ.get(
    "GEMINI_MODELS",
    "gemini-3.8-flash,gemini-3.5-flash,gemini-3.5-flash-lite,gemini-3.1-flash-lite",
).split(",") if m.strip()]
DELAI_S = int(os.environ.get("GEMINI_TIMEOUT", "30"))
PAUSE_ECHEC_S = 10 * 60  # un modèle en échec est sauté pendant 10 min
CACHE_TTL_S = 24 * 3600


def log(msg):
    print(f"[gemini] {msg}", file=sys.stderr, flush=True)


def _etat():
    try:
        return json.loads(ETAT.read_text())
    except (OSError, ValueError):
        return {}


def _marquer(modele, ok):
    etat = _etat()
    if ok:
        etat.pop(modele, None)
    else:
        etat[modele] = time.time()
    ETAT.parent.mkdir(exist_ok=True)
    ETAT.write_text(json.dumps(etat))


def modeles_disponibles(ordre=None, etiquette=""):
    etat = _etat()
    liste = ordre or MODELES
    dispo = [m for m in liste if time.time() - etat.get(m + etiquette, 0) > PAUSE_ECHEC_S]
    # Si tous sont en pause, on retente quand même le dernier (le plus disponible).
    return dispo or liste[-1:]


def client():
    # Variable d'environnement, sinon fichier privé ~/.config/gemini/api_key (chmod 600) :
    # toutes les sessions Claude et leurs agents y ont accès sans exporter la clé partout.
    cle = os.environ.get("GEMINI_API_KEY", "").strip()
    if not cle:
        fichier = Path.home() / ".config" / "gemini" / "api_key"
        try:
            cle = fichier.read_text().strip()
        except OSError:
            pass
    if not cle:
        raise RuntimeError("Clé Gemini introuvable : ni GEMINI_API_KEY, ni ~/.config/gemini/api_key.")
    from google import genai
    from google.genai import types
    return genai.Client(api_key=cle, http_options=types.HttpOptions(timeout=DELAI_S * 1000))


def _erreur_passagere(e):
    txt = f"{type(e).__name__} {e}"
    return any(k in txt for k in ("429", "RESOURCE_EXHAUSTED", "503", "504", "500",
                                  "DEADLINE", "UNAVAILABLE", "Timeout", "timed out",
                                  "404", "NOT_FOUND"))


def generer(contenu, config=None, ordre=None, etiquette=""):
    """Appelle Gemini avec la cascade. Renvoie (texte, réponse brute, modèle).
    « etiquette » sépare l'état du disjoncteur (ex. « +google » : le quota de la
    recherche Google est distinct de celui de la génération simple)."""
    c = client()
    derniere = None
    for m in modeles_disponibles(ordre, etiquette):
        debut = time.time()
        try:
            r = c.models.generate_content(model=m, contents=contenu, config=config)
            texte = (r.text or "").strip()
            if not texte:
                raise RuntimeError("réponse vide (filtrage de sécurité possible)")
            _marquer(m + etiquette, True)
            log(f"{m} OK en {time.time() - debut:.0f} s")
            return texte, r, m
        except Exception as e:  # noqa: BLE001
            derniere = e
            log(f"{m} échec en {time.time() - debut:.0f} s : {type(e).__name__}: {str(e)[:160]}")
            if _erreur_passagere(e):
                _marquer(m + etiquette, False)
                continue
            if "réponse vide" in str(e):
                continue
            raise
    raise RuntimeError(f"Tous les modèles Gemini ont échoué. Dernière erreur : {derniere}")


def cache_lire(cle):
    f = CACHE / (hashlib.sha256(cle.encode()).hexdigest()[:24] + ".json")
    try:
        d = json.loads(f.read_text())
        if time.time() - d["t"] < CACHE_TTL_S:
            return d["texte"]
    except (OSError, ValueError, KeyError):
        pass
    return None


def cache_ecrire(cle, texte):
    CACHE.mkdir(exist_ok=True)
    f = CACHE / (hashlib.sha256(cle.encode()).hexdigest()[:24] + ".json")
    f.write_text(json.dumps({"t": time.time(), "cle": cle[:200], "texte": texte}, ensure_ascii=False))
