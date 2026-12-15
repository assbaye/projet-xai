"""Client LLM commun : API compatible OpenAI, cache disque, retries sur 429, journal JSONL.

Tous les appels du projet (générateurs ET juge) passent par `call_llm`, pour que
les prompts, paramètres et réponses soient journalisés de la même façon.

Les URL de base ci-dessous sont à vérifier dans la documentation de chaque
fournisseur au moment de l'utilisation.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import random
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI, RateLimitError

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "cache" / "llm"
LOG_FILE = ROOT / "logs" / "llm_calls.jsonl"

# fournisseur -> (URL de base compatible OpenAI, variable d'environnement de la clé)
PROVIDERS = {
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
    "mistral": ("https://api.mistral.ai/v1", "MISTRAL_API_KEY"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/", "GEMINI_API_KEY"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "cerebras": ("https://api.cerebras.ai/v1", "CEREBRAS_API_KEY"),
    "deepseek": ("https://api.deepseek.com", "DEEPSEEK_API_KEY"),
    "nvidia": ("https://integrate.api.nvidia.com/v1", "NVIDIA_API_KEY"),
}


def _client(provider: str) -> OpenAI:
    base_url, env_var = PROVIDERS[provider]
    api_key = os.environ.get(env_var)
    if not api_key:
        raise RuntimeError(f"Clé manquante : renseignez {env_var} dans votre fichier .env")
    return OpenAI(base_url=base_url, api_key=api_key)


def _cache_key(provider: str, model: str, system: str, user: str, temperature: float) -> str:
    payload = json.dumps(
        {"provider": provider, "model": model, "system": system, "user": user, "temperature": temperature},
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def call_llm(
    provider: str,
    model: str,
    system: str,
    user: str,
    temperature: float = 0.2,
    prompt_version: str = "",
    tag: str = "",
    max_retries: int = 6,
) -> dict:
    """Appelle un LLM et renvoie {"text", "cached", "record"}.

    - provider / model : identifiant exact, journalisé tel quel.
    - temperature : ~0.2 pour les générateurs, 0 pour le juge.
    - prompt_version : ex. "n2_v3", pour retrouver la version du prompt utilisée.
    - tag : libre (ex. "instance=07;type=shap;profil=parents").
    Une réponse déjà en cache n'est pas rappelée (ni comptée dans les quotas).
    """
    key = _cache_key(provider, model, system, user, temperature)
    cache_file = CACHE_DIR / f"{key}.json"
    if cache_file.exists():
        record = json.loads(cache_file.read_text(encoding="utf-8"))
        return {"text": record["response"], "cached": True, "record": record}

    client = _client(provider)
    last_error: Exception | None = None
    for attempt in range(max_retries):
        try:
            resp = client.chat.completions.create(
                model=model,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
            text = resp.choices[0].message.content or ""
            break
        except RateLimitError as e:  # 429 : quota dépassé -> attente exponentielle
            last_error = e
            time.sleep(min(2**attempt + random.random(), 60))
    else:
        raise RuntimeError(f"Échec après {max_retries} tentatives : {last_error}")

    record = {
        "date": dt.datetime.now(dt.timezone.utc).isoformat(),
        "provider": provider,
        "model": model,
        "temperature": temperature,
        "prompt_version": prompt_version,
        "tag": tag,
        "system": system,
        "user": user,
        "response": text,
    }
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return {"text": text, "cached": False, "record": record}
