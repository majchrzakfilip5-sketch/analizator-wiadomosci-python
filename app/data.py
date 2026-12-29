"""Dane demo. Jedyne miejsce, które zna format pliku źródłowego.

`messages.json` ma kształt odpowiedzi API marketplace'u. Podłączenie
prawdziwego źródła oznacza podmianę funkcji `_load_messages`.
"""

import json

from app.config import ROOT
from app.models import Advice, Message, Product

_CHANNELS = {"MARKETPLACE": "Marketplace", "EMAIL": "E-mail", "SHOP": "Sklep"}


def _read(name: str) -> dict:
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


def _load_messages(payload: dict) -> list[Message]:
    return [
        Message(
            product_id=item["offer"]["sku"],
            cause=item["classification"]["category"],
            text=item["body"],
            channel=_CHANNELS.get(item["channel_code"], ""),
        )
        for item in payload["data"]
    ]


_payload = _read("messages.json")

PRODUCTS: dict[str, Product] = {
    item["sku"]: Product(id=item["sku"], name=item["title"], department=item["department"])
    for item in _payload["catalog"]
}
MESSAGES: list[Message] = _load_messages(_payload)
ADVICE: dict[str, Advice] = {
    product_id: Advice(**item) for product_id, item in _read("advice.json")["products"].items()
}
EXAMPLES: dict[str, list[str]] = _read("examples.json")
