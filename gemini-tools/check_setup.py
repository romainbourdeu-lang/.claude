import os
import sys

def check_env():
    print("1. Vérification environnement...")
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        print("   [KO] GEMINI_API_KEY est vide ou absent.")
        return None
    print(f"   [OK] GEMINI_API_KEY détectée ({key[:4]}...{key[-4:]})")
    return key

def check_gemini(api_key: str):
    print("2. Test appel Gemini (gemini-3.8-flash)...")
    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        resp = client.models.generate_content(
            model="gemini-3.8-flash",
            contents="Réponds uniquement par le mot OK en majuscules.",
        )
        text = (resp.text or "").strip()
        print(f"   [OK] Réponse reçue : {text!r}")
        return True
    except Exception as e:
        print(f"   [KO] Erreur Gemini : {type(e).__name__}: {e}")
        return False

def check_web_search():
    print("3. Test recherche web (ddgs)...")
    try:
        from ddgs import DDGS
        results = list(DDGS().text("python release notes", max_results=2))
        if not results:
            print("   [KO] Aucun résultat retourné par DDGS.")
            return False
        print(f"   [OK] {len(results)} résultat(s) trouvé(s) — ex. : {results[0].get('title')}")
        return True
    except ImportError:
        print("   [KO] Module 'ddgs' non installé. Lance : pip install ddgs")
        return False
    except Exception as e:
        print(f"   [KO] Erreur recherche web : {type(e).__name__}: {e}")
        return False

def main():
    key = check_env()
    ok_gemini = check_gemini(key) if key else False
    ok_web = check_web_search()

    print("\n--- RÉSUMÉ ---")
    print(f"Clé API & Gemini 3.8 Flash : {'OK' if ok_gemini else 'ÉCHEC'}")
    print(f"Recherche web (ddgs)       : {'OK' if ok_web else 'ÉCHEC'}")
    sys.exit(0 if (ok_gemini and ok_web) else 1)

if __name__ == "__main__":
    main()
