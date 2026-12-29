"""Wspólne typy: powody, produkty, wiadomości, rady i stan sesji."""

from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from app.config import MAX_ADDED, MAX_TEXT

Cause = Literal[
    "uszkodzenie_transport",
    "rozmiar",
    "status_przesylki",
    "parametry",
    "jakosc_reklamacja",
    "inne",
]

# Powody zapisane tak, jak powiedziałby je pracownik sklepu.
CAUSE_LABELS: dict[str, str] = {
    "uszkodzenie_transport": "Uszkodzona paczka",
    "rozmiar": "Problem z rozmiarem",
    "status_przesylki": "Gdzie jest paczka",
    "parametry": "Brak informacji w opisie",
    "jakosc_reklamacja": "Wada produktu",
    "inne": "Inna sprawa",
}

# Te powody to reklamacje. Pozostałe to pytania.
COMPLAINTS = {"uszkodzenie_transport", "jakosc_reklamacja"}


class Product(BaseModel):
    id: str
    name: str
    department: Literal["odziez", "elektronika"]


class Message(BaseModel):
    product_id: str
    cause: Cause
    text: str = Field(max_length=MAX_TEXT)
    channel: str = ""
    added: bool = False


class Advice(BaseModel):
    cause: Cause
    headline: str = Field(max_length=200)
    text: str = Field(max_length=1200)


class SessionState(BaseModel):
    """To, co użytkownik dodał w tej sesji.

    Stan podróżuje w ukrytym polu formularza, więc serwer niczego nie
    przechowuje, a odświeżenie strony przywraca dane demo. Pole pochodzi
    z przeglądarki, dlatego przy odczycie jest w całości walidowane.
    """

    messages: list[Message] = Field(default_factory=list, max_length=MAX_ADDED)
    advice: dict[str, Advice] = Field(default_factory=dict, max_length=20)

    @classmethod
    def load(cls, raw: str) -> "SessionState":
        if not raw:
            return cls()
        try:
            state = cls.model_validate_json(raw)
        except ValidationError:
            return cls()
        for message in state.messages:
            message.added = True
        return state

    def dump(self) -> str:
        return self.model_dump_json()
