"""Limit zapytań do AI na adres IP, trzymany w pamięci procesu."""

import math
import os
import time
from threading import Lock

_lock = Lock()
_windows: dict[str, tuple[int, float]] = {}


def check_rate_limit(key: str, now: float | None = None) -> int:
    """Zwraca 0, gdy można wysłać zapytanie, albo liczbę minut oczekiwania."""
    limit = int(os.getenv("RATE_LIMIT_MAX") or 100)
    window = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS") or 600)
    now = time.time() if now is None else now

    with _lock:
        for old in [k for k, (_, reset) in _windows.items() if reset <= now]:
            del _windows[old]
        count, reset = _windows.get(key, (0, now + window))
        if count >= limit:
            return max(1, math.ceil((reset - now) / 60))
        _windows[key] = (count + 1, reset)
        return 0
