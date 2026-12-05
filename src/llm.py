"""Module unique d'appel au LLM (API compatible OpenAI : Groq, Gemini, Ollama...)."""
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

# Charge le fichier .env situé à la racine du projet
load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def ask_llm(system: str, user: str, temperature: float = 0.2, max_retries: int = 4) -> str:
    """Envoie un prompt au LLM et retourne le texte de la réponse."""
    api_key = os.getenv("LLM_API_KEY", "")
    base_url = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/")
    model = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")

    if not api_key and "localhost" not in base_url:
        raise RuntimeError("LLM_API_KEY manquante : vérifie ton fichier .env")

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }

    for essai in range(max_retries):
        r = requests.post(f"{base_url}/chat/completions", headers=headers, json=payload, timeout=120)
        # 429 = trop de requêtes (limite gratuite) ; 5xx = erreur serveur -> on attend et on réessaie
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(3 * (2 ** essai))
            continue
        if r.status_code != 200:
            raise RuntimeError(f"Erreur LLM {r.status_code} : {r.text[:300]}")
        return r.json()["choices"][0]["message"]["content"].strip()

    raise RuntimeError("LLM indisponible après plusieurs essais (limite de débit ?). Réessaie dans une minute.")


if __name__ == "__main__":
    print(ask_llm("Tu es un assistant utile.", "Dis bonjour en une phrase."))