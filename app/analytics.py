"""Liczenie powodów i wybór głównego powodu. Zwykły kod, bez AI."""

from collections import Counter
from dataclasses import dataclass

from app.data import ADVICE, MESSAGES, PRODUCTS
from app.fallback_advice import fallback_advice
from app.models import CAUSE_LABELS, COMPLAINTS, Advice, Message, Product, SessionState


@dataclass
class CauseBar:
    cause: str
    label: str
    count: int
    width: float
    is_main: bool
    is_complaint: bool


@dataclass
class ProductReport:
    product: Product
    messages: list[Message]
    counts: Counter
    main_cause: str
    advice: Advice
    changed: bool

    @property
    def total(self) -> int:
        return len(self.messages)

    @property
    def complaints(self) -> int:
        return sum(self.counts[cause] for cause in COMPLAINTS)

    @property
    def main_label(self) -> str:
        return CAUSE_LABELS[self.main_cause]

    @property
    def bars(self) -> list[CauseBar]:
        top = max(self.counts.values())
        ordered = sorted(
            self.counts.items(), key=lambda item: (item[0] != self.main_cause, -item[1])
        )
        return [
            CauseBar(
                cause=cause,
                label=CAUSE_LABELS[cause],
                count=count,
                width=100 * count / top,
                is_main=cause == self.main_cause,
                is_complaint=cause in COMPLAINTS,
            )
            for cause, count in ordered
        ]

    def needed_to_change(self, cause: str) -> int | None:
        """Ile wiadomości o tym powodzie brakuje, żeby został głównym."""
        if cause in (self.main_cause, "inne"):
            return None
        return self.counts[self.main_cause] + 1 - self.counts[cause]


def find_main_cause(start: str, messages: list[Message]) -> tuple[str, Counter]:
    """Główny powód zmienia się dopiero, gdy inny ma od niego więcej wiadomości.

    Remis niczego nie zmienia, a „inne” nigdy nie zostaje głównym powodem.
    """
    main = start
    counts = Counter(message.cause for message in messages if not message.added)
    for message in messages:
        if not message.added:
            continue
        counts[message.cause] += 1
        if message.cause != "inne" and counts[message.cause] > counts[main]:
            main = message.cause
    return main, counts


def build_report(product_id: str, state: SessionState) -> ProductReport:
    product = PRODUCTS[product_id]
    messages = [m for m in MESSAGES + state.messages if m.product_id == product_id]
    original = ADVICE[product_id]
    main, counts = find_main_cause(original.cause, messages)

    saved = state.advice.get(product_id)
    if main == original.cause:
        advice = original
    elif saved and saved.cause == main:
        advice = saved
    else:
        advice = fallback_advice(main, product.department)

    return ProductReport(product, messages, counts, main, advice, main != original.cause)


def build_all_reports(state: SessionState) -> list[ProductReport]:
    """Kolejność jest stała, żeby po dodaniu wiadomości produkt nie zmieniał miejsca."""
    return [build_report(product_id, state) for product_id in PRODUCTS]


def plural(count: int, one: str, few: str, many: str) -> str:
    """Polska odmiana po liczbie: 1 wiadomość, 2 wiadomości, 5 wiadomości."""
    if count == 1:
        return one
    if count % 10 in (2, 3, 4) and count % 100 not in (12, 13, 14):
        return few
    return many
