"""Proveedor de LLM intercambiable vía LLM_PROVIDER (none | ollama | gemini)."""
import os

from openai import OpenAI

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
OLLAMA_BASE_URL = "http://localhost:11434/v1"


def get_client() -> tuple[OpenAI, str] | None:
    """Devuelve (cliente, modelo) o None si LLM_PROVIDER=none."""
    provider = os.getenv("LLM_PROVIDER", "none").lower()
    if provider == "none":
        return None
    if provider == "ollama":
        return OpenAI(base_url=OLLAMA_BASE_URL, api_key="ollama"), os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
    if provider == "gemini":
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise SystemExit("LLM_PROVIDER=gemini requiere GEMINI_API_KEY en .env")
        return OpenAI(base_url=GEMINI_BASE_URL, api_key=key), os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    raise SystemExit(f"LLM_PROVIDER desconocido: {provider!r} (usa none, ollama o gemini)")


def complete(client: OpenAI, model: str, system: str, user: str) -> str:
    resp = client.chat.completions.create(
        model=model,
        temperature=0,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
    )
    return resp.choices[0].message.content or ""
