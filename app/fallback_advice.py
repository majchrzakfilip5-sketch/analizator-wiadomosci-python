"""Rady zapasowe: używane tylko wtedy, gdy AI nie napisze nowej rady."""

from app.models import Advice

_BY_DEPARTMENT = {
    ("rozmiar", "odziez"): (
        "Dodaj wymiary w centymetrach",
        "Dodaj tabelę wymiarów w centymetrach dla każdego rozmiaru, opis kroju i wzrost modela na zdjęciach.",
    ),
    ("rozmiar", "elektronika"): (
        "Podaj wymiary produktu",
        "Dodaj wymiary, wagę i zdjęcie pokazujące skalę, a przy produktach regulowanych także zakres regulacji.",
    ),
    ("parametry", "odziez"): (
        "Uzupełnij opis materiału",
        "Dodaj skład materiału, gramaturę, instrukcję prania i zdjęcia tkaniny z bliska.",
    ),
    ("parametry", "elektronika"): (
        "Uzupełnij specyfikację",
        "Dodaj pełną tabelę specyfikacji, listę zgodnych urządzeń i odpowiedzi na najczęstsze pytania.",
    ),
}

_COMMON = {
    "uszkodzenie_transport": (
        "Wzmocnij opakowanie wysyłkowe",
        "Użyj kartonu zamiast koperty, dodaj wypełniacz i oznacz paczkę jako delikatną. W opisie wskaż, jak zgłosić szkodę.",
    ),
    "status_przesylki": (
        "Informuj o wysyłce, zanim klient zapyta",
        "Wysyłaj automatycznie numer śledzenia, podaj realny termin wysyłki i uprzedzaj o opóźnieniach.",
    ),
    "jakosc_reklamacja": (
        "Sprawdź partię i porównaj z opisem",
        "Sprawdź partię towaru u dostawcy i upewnij się, że oferta nie obiecuje więcej, niż produkt daje.",
    ),
}


def fallback_advice(cause: str, department: str) -> Advice:
    headline, text = _BY_DEPARTMENT.get((cause, department)) or _COMMON[cause]
    return Advice(cause=cause, headline=headline, text=text)
