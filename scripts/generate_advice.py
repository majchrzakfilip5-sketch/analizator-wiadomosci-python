"""Pisze przez AI rady startowe dla wszystkich produktów i zapisuje je w data/advice.json.

Uruchomienie: python -m scripts.generate_advice
"""

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from app.ai import write_advice
from app.config import ROOT, get_provider
from app.data import ADVICE, MESSAGES, PRODUCTS


def advice_for(product_id: str) -> tuple[str, dict]:
    messages = [message for message in MESSAGES if message.product_id == product_id]
    advice = write_advice(PRODUCTS[product_id], ADVICE[product_id].cause, messages)
    return product_id, advice.model_dump()


def main() -> None:
    with ThreadPoolExecutor(4) as pool:
        products = dict(pool.map(advice_for, PRODUCTS))
    payload = {
        "generated_at": date.today().isoformat(),
        "model": get_provider().model,
        "products": products,
    }
    path = ROOT / "data" / "advice.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
