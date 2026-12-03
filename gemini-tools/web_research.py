#!/usr/bin/env python3
"""Recherche web synthétisée par Gemini (clé API).

Usage : web_research.py [--profond] [--sans-cache] "<requête en mots-clés>"

1. Recherche Google intégrée à Gemini (si le quota la permet) ;
2. sinon DuckDuckGo (moteurs auto puis bing) + lecture des pages, synthèse par Gemini.
Délai maximal par appel, cascade de modèles, cache 24 h : voir gemini_common.py.
Sortie : synthèse en puces avec [Source X] et URLs. Diagnostics sur stderr.
"""
import argparse
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gemini_common as g  # noqa: E402

CONSIGNE = (
    "Tu es un assistant de recherche technique. Tu prépares une synthèse dense et fiable "
    "pour un autre LLM (Claude) qui prendra les décisions.\n"
    "- Sois concis et structuré (puces), précis sur les versions, commandes, API, chiffres et dates.\n"
    "- Cite tes sources avec [Source X] et liste les URLs utiles à la fin.\n"
    "- Signale clairement ce qui est absent, incertain ou contradictoire entre sources.\n"
    "- 400 mots maximum.\n"
)


def via_google(requete):
    from google.genai import types
    config = types.GenerateContentConfig(tools=[types.Tool(google_search=types.GoogleSearch())])
    texte, r, m = g.generer(CONSIGNE + f"\nRequête : {requete}", config=config, etiquette="+google")
    urls = []
    try:
        for ch in r.candidates[0].grounding_metadata.grounding_chunks or []:
            if ch.web and ch.web.uri:
                urls.append(f"- {ch.web.title or ''} {ch.web.uri}")
    except (AttributeError, IndexError, TypeError):
        pass
    if urls:
        texte += "\n\nSources (recherche Google) :\n" + "\n".join(urls[:10])
    return texte


def page_texte(url, max_car):
    import httpx
    from bs4 import BeautifulSoup
    try:
        r = httpx.get(url, timeout=6.0, follow_redirects=True,
                      headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) research-script"})
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        for t in soup(["script", "style", "nav", "footer", "header", "aside"]):
            t.decompose()
        return " ".join(soup.get_text(" ", strip=True).split())[:max_car]
    except Exception:  # noqa: BLE001
        return ""


def chercher_ddg(requete, n):
    from ddgs import DDGS
    for backend in ("auto", "bing", "duckduckgo", "brave"):
        try:
            res = list(DDGS(timeout=8).text(requete, max_results=n, backend=backend))
            if res:
                g.log(f"DuckDuckGo ({backend}) : {len(res)} résultats")
                return res
        except Exception as e:  # noqa: BLE001
            g.log(f"DuckDuckGo ({backend}) : {type(e).__name__}: {str(e)[:100]}")
    return []


def via_ddg(requete, n, max_car):
    res = chercher_ddg(requete, n)
    if not res:
        mots = [w for w in re.findall(r"[\wÀ-ÿ.+-]+", requete) if len(w) > 2][:6]
        if mots and " ".join(mots) != requete:
            res = chercher_ddg(" ".join(mots), n)
    if not res:
        return None
    with ThreadPoolExecutor(max_workers=n) as ex:
        pages = list(ex.map(lambda it: page_texte(it.get("href", ""), max_car) if it.get("href") else "", res))
    blocs = []
    for i, (it, page) in enumerate(zip(res, pages), 1):
        contenu = page if len(page) > len(it.get("body", "")) else it.get("body", "")
        blocs.append(f"[Source {i}] {it.get('title', '')}\nURL: {it.get('href', '')}\nContenu: {contenu}")
    prompt = (CONSIGNE + "- Réponds uniquement à partir des sources ci-dessous.\n\n"
              f"Requête : {requete}\n\nSources :\n" + "\n\n---\n\n".join(blocs))
    texte, _, _ = g.generer(prompt)
    return texte


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profond", action="store_true", help="plus de sources, pages plus longues")
    ap.add_argument("--sans-cache", action="store_true")
    ap.add_argument("--ddg", action="store_true", help="forcer DuckDuckGo (sans recherche Google)")
    ap.add_argument("requete", nargs="+")
    a = ap.parse_args()
    requete = " ".join(a.requete).strip()
    cle = f"web|{a.profond}|{requete}"
    if not a.sans_cache and (c := g.cache_lire(cle)):
        g.log("réponse en cache")
        print(c)
        return 0
    texte = None
    if not a.ddg:
        try:
            texte = via_google(requete)
        except Exception as e:  # noqa: BLE001
            g.log(f"recherche Google indisponible ({str(e)[:120]}), passage à DuckDuckGo")
    if texte is None:
        try:
            texte = via_ddg(requete, 8 if a.profond else 4, 5000 if a.profond else 3000)
        except Exception as e:  # noqa: BLE001
            print(f"Erreur : {type(e).__name__}: {e}", file=sys.stderr)
            return 1
    if not texte:
        print(f"Aucun résultat pour {requete!r} : essaie des mots-clés plus courts, en anglais.")
        return 1
    g.cache_ecrire(cle, texte)
    print(texte)
    return 0


if __name__ == "__main__":
    sys.exit(main())
