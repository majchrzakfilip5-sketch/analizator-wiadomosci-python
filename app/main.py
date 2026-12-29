"""Serwer: jedna strona, jeden formularz.

GET  /   strona z danymi demo
POST /   wysłany formularz: analiza wiadomości albo reset

Odpowiedzią jest zawsze cała strona złożona w Pythonie.
"""

import logging
from dataclasses import dataclass
from typing import Annotated

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import ai
from app.analytics import ProductReport, build_all_reports, build_report, plural
from app.config import GITHUB_URL, MAX_ADDED, MAX_TEXT, MIN_TEXT, MODEL_LABEL, ROOT, get_provider
from app.data import EXAMPLES, PRODUCTS
from app.models import CAUSE_LABELS, Message, SessionState
from app.rate_limit import check_rate_limit

log = logging.getLogger("uvicorn.error")

app = FastAPI(title="Analizator wiadomości od klientów", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=ROOT / "app" / "static"), name="static")

templates = Jinja2Templates(directory=ROOT / "app" / "templates")
templates.env.globals.update(
    plural=plural,
    cause_labels=CAUSE_LABELS,
    github_url=GITHUB_URL,
    model_label=MODEL_LABEL,
    min_text=MIN_TEXT,
    max_text=MAX_TEXT,
)


@dataclass
class Result:
    """Wynik analizy pokazywany pod formularzem."""

    cause: str
    label: str
    confident: bool
    reason: str
    tip: str
    previous_label: str | None  # poprzedni główny powód, jeśli właśnie się zmienił
    needed: int | None  # ilu wiadomości brakuje do zmiany głównego powodu


class FormError(Exception):
    def __init__(self, status: int, message: str):
        self.status = status
        self.message = message


def render(
    request: Request,
    state: SessionState,
    product_id: str,
    text: str = "",
    result: Result | None = None,
    error: str | None = None,
    status: int = 200,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "examples": EXAMPLES,
            "product_id": product_id,
            "reports": build_all_reports(state),
            "state": state.dump(),
            "added": len(state.messages),
            "text": text,
            "result": result,
            "error": error,
        },
        status_code=status,
    )


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    return forwarded or (request.client.host if request.client else "nieznany")


def analyze(request: Request, state: SessionState, product_id: str, text: str) -> Result:
    """Sprawdza dane, pyta AI, dopisuje wiadomość do stanu i liczy skutki."""
    if len(text) < MIN_TEXT:
        raise FormError(400, f"Wiadomość musi mieć co najmniej {MIN_TEXT} znaków.")
    if len(text) > MAX_TEXT:
        raise FormError(400, f"Wiadomość może mieć najwyżej {MAX_TEXT} znaków.")
    if len(state.messages) >= MAX_ADDED:
        raise FormError(400, f"To już {MAX_ADDED} dodanych wiadomości. Przywróć dane demo, żeby zacząć od nowa.")
    if get_provider() is None:
        raise FormError(503, "Analiza jest wyłączona, bo na serwerze nie ustawiono klucza API.")
    if minutes := check_rate_limit(client_ip(request)):
        raise FormError(429, f"Wykorzystano limit analiz. Spróbuj ponownie za {minutes} min.")

    product = PRODUCTS[product_id]
    before = build_report(product_id, state)

    try:
        analysis = ai.analyze_message(text, product)
    except ai.AiUnavailable as error:
        log.warning("Analiza wiadomości nie powiodła się: %s", error)
        raise FormError(502, "Model AI nie odpowiedział. Spróbuj ponownie za chwilę.") from error

    state.messages.append(Message(product_id=product_id, cause=analysis.powod, text=text, added=True))
    after = build_report(product_id, state)
    main_changed = after.main_cause != before.main_cause

    if main_changed and after.changed:
        refresh_advice(state, after)

    return Result(
        cause=analysis.powod,
        label=CAUSE_LABELS[analysis.powod],
        confident=analysis.pewnosc == "wysoka",
        reason=analysis.uzasadnienie,
        tip=analysis.rada,
        previous_label=before.main_label if main_changed else None,
        needed=after.needed_to_change(analysis.powod),
    )


def refresh_advice(state: SessionState, report: ProductReport) -> None:
    """Nowy główny powód to nowa rada. Bez odpowiedzi AI zostaje rada zapasowa."""
    try:
        state.advice[report.product.id] = ai.write_advice(
            report.product, report.main_cause, report.messages
        )
    except ai.AiUnavailable as error:
        log.warning("Nowa rada nie powstała, używam zapasowej: %s", error)


@app.get("/", response_class=HTMLResponse)
def show_page(request: Request):
    return render(request, SessionState(), next(iter(PRODUCTS)))


@app.post("/", response_class=HTMLResponse)
def submit_form(
    request: Request,
    akcja: Annotated[str, Form()] = "analizuj",
    produkt: Annotated[str, Form()] = "",
    tekst: Annotated[str, Form()] = "",
    stan: Annotated[str, Form()] = "",
):
    text = tekst.replace("\r\n", "\n").strip()
    state = SessionState.load(stan)
    if produkt not in PRODUCTS:
        first = next(iter(PRODUCTS))
        return render(request, state, first, text, error="Nieznany produkt.", status=400)
    if akcja == "reset":
        return render(request, SessionState(), produkt)
    try:
        result = analyze(request, state, produkt, text)
    except FormError as error:
        return render(request, state, produkt, text, error=error.message, status=error.status)
    return render(request, state, produkt, text, result=result)
