"""Ustawienia ze zmiennych środowiskowych."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

GITHUB_URL = "https://github.com/majchrzakfilip5-sketch/analizator-wiadomosci-python"

# Nazwa modelu pokazywana w stopce strony.
MODEL_LABEL = "GPT-6 Luna"

MIN_TEXT = 10
MAX_TEXT = 600
# Ile wiadomości można dodać w jednej sesji.
MAX_ADDED = 30


@dataclass(frozen=True)
class Provider:
    api_key: str
    model: str
    effort: str
    base_url: str = "https://api.openai.com/v1"


def get_provider() -> Provider | None:
    """Ustawienia OpenAI albo None, gdy nie ma klucza."""
    if key := os.getenv("OPENAI_API_KEY"):
        return Provider(
            api_key=key,
            model=os.getenv("OPENAI_MODEL") or "gpt-6-luna",
            effort=os.getenv("OPENAI_EFFORT") or "none",
        )
    return None


def ai_timeout() -> float:
    return float(os.getenv("AI_TIMEOUT_SECONDS") or 5)
