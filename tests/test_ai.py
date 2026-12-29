"""Sprawdza prawdziwe zapytania HTTP wysyłane do dostawców, na lokalnym serwerze zastępczym."""

import json
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest

from app import ai
from app.config import get_provider
from app.data import PRODUCTS

PRODUCT = PRODUCTS["KRT-NORD-01"]
GOOD = {"powod": "rozmiar", "pewnosc": "wysoka", "uzasadnienie": "Rękawy.", "rada": "Dodaj wymiary."}


@pytest.fixture
def server(monkeypatch):
    seen = {"content": json.dumps(GOOD), "requests": []}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            seen["requests"].append((self.path, self.headers["Authorization"], json.loads(body)))
            message = {"role": "assistant", "content": seen["content"]}
            reply = json.dumps({
                "id": "x", "object": "chat.completion", "created": 0, "model": "x",
                "choices": [{"index": 0, "finish_reason": "stop", "message": message}],
            }).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(reply)))
            self.end_headers()
            self.wfile.write(reply)

        def log_message(self, *_):
            pass

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_port}/v1"
    monkeypatch.setattr(ai, "get_provider", lambda: replace(get_provider(), base_url=url))
    yield seen
    httpd.shutdown()
    httpd.server_close()


def test_request_uses_luna_without_reasoning(server):
    assert ai.analyze_message("Rękawy są za krótkie.", PRODUCT).powod == "rozmiar"
    path, authorization, body = server["requests"][0]
    assert path == "/v1/chat/completions"
    assert authorization == "Bearer test"
    assert body["model"] == "gpt-6-luna"
    assert body["reasoning_effort"] == "none"
    assert "temperature" not in body
    schema = body["response_format"]["json_schema"]
    assert schema["strict"] is True
    assert schema["schema"]["additionalProperties"] is False
    assert set(schema["schema"]["required"]) == set(GOOD)


def test_low_confidence_is_never_a_guess(server):
    server["content"] = json.dumps({**GOOD, "pewnosc": "niska"})
    assert ai.analyze_message("Nie wiem co to.", PRODUCT).powod == "inne"


@pytest.mark.parametrize("content", ["", "to nie json", '{"powod": "zmyslony"}'])
def test_unusable_answer_is_reported(server, content):
    server["content"] = content
    with pytest.raises(ai.AiUnavailable):
        ai.analyze_message("Rękawy są za krótkie.", PRODUCT)
