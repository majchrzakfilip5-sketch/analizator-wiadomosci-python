import pytest
from fastapi.testclient import TestClient

from app import ai, rate_limit
from app.main import app


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    """Testy nigdy nie łączą się z prawdziwym modelem ani nie używają prawdziwych kluczy."""
    for name in ("OPENAI_MODEL", "OPENAI_EFFORT", "RATE_LIMIT_MAX"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    rate_limit._windows.clear()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def fake_ai(monkeypatch):
    """Podmienia oba zapytania do AI. Powód ustawia się przez fake_ai["powod"]."""
    settings = {"powod": "jakosc_reklamacja", "pewnosc": "wysoka", "nowe_rady": 0}

    def analyze_message(text, product):
        return ai.Analysis(
            powod=settings["powod"], pewnosc=settings["pewnosc"],
            uzasadnienie="Powód testowy.", rada="Rada dla wiadomości.",
        )

    def write_advice(product, cause, messages):
        settings["nowe_rady"] += 1
        return ai.Advice(cause=cause, headline="Nowa rada testowa", text="Treść nowej rady.")

    monkeypatch.setattr(ai, "analyze_message", analyze_message)
    monkeypatch.setattr(ai, "write_advice", write_advice)
    return settings
