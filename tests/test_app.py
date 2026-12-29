import html
import re

from app import ai
from app.data import ADVICE, PRODUCTS

JACKET = "KRT-NORD-01"
TEXT = "Zamek pękł po tygodniu noszenia."


def state_of(response):
    return html.unescape(re.search(r'name="stan" value="([^"]*)"', response.text).group(1))


def post(client, stan="", **fields):
    return client.post("/", data={"produkt": JACKET, "tekst": TEXT, "stan": stan, **fields})


def test_page_lists_every_product_with_cause_and_advice(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.text.count('<article class="product"') == 12
    for product_id, product in PRODUCTS.items():
        assert product.name in response.text
        assert ADVICE[product_id].headline in response.text


def test_two_messages_produce_new_cause_and_new_advice(client, fake_ai):
    first = post(client)
    assert "Jeszcze 1 wiadomość tego typu" in first.text
    assert "Nowa rada testowa" not in first.text
    assert fake_ai["nowe_rady"] == 0

    second = post(client, state_of(first))
    assert "To teraz najczęstszy powód przy tym produkcie" in second.text
    assert "Nowa rada testowa" in second.text
    assert fake_ai["nowe_rady"] == 1

    third = post(client, state_of(second))
    assert "Nowa rada testowa" in third.text  # rada zostaje na liście produktów
    assert fake_ai["nowe_rady"] == 1


def test_fallback_advice_when_second_ai_call_fails(client, fake_ai, monkeypatch):
    def broken(*_):
        raise ai.AiUnavailable("brak odpowiedzi")

    monkeypatch.setattr(ai, "write_advice", broken)
    second = post(client, state_of(post(client)))
    assert second.status_code == 200
    assert "Sprawdź partię i porównaj z opisem" in second.text


def test_low_confidence_asks_for_details(client, fake_ai):
    fake_ai.update(powod="inne", pewnosc="niska")
    response = post(client)
    assert "Za mało informacji" in response.text
    assert "O co dopytać klienta" in response.text


def test_reset(client, fake_ai):
    state = state_of(post(client))
    assert '"messages":[]' in state_of(post(client, state, akcja="reset"))


def test_invalid_input(client, fake_ai):
    assert post(client, tekst="krótko").status_code == 400
    assert post(client, tekst="a" * 601).status_code == 400
    assert post(client, produkt="NIE-MA").status_code == 400


def test_broken_state_falls_back_to_demo(client, fake_ai):
    for bad in ("to nie json", '{"messages":[{"cause":"zly"}]}'):
        response = post(client, bad)
        assert response.status_code == 200
        assert "Jeszcze 1 wiadomość" in response.text


def test_user_text_is_escaped(client, fake_ai):
    response = post(client, tekst="<script>alert(1)</script> zepsute")
    assert "<script>alert(1)" not in response.text


def test_missing_key(client, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY")
    response = post(client)
    assert response.status_code == 503
    assert "nie ustawiono klucza API" in response.text


def test_ai_failure_keeps_state(client, fake_ai, monkeypatch):
    state = state_of(post(client))

    def broken(*_):
        raise ai.AiUnavailable("brak odpowiedzi")

    monkeypatch.setattr(ai, "analyze_message", broken)
    response = post(client, state)
    assert response.status_code == 502
    assert state_of(response) == state


def test_rate_limit(client, fake_ai, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_MAX", "2")
    assert [post(client).status_code for _ in range(3)] == [200, 200, 429]


def test_ai_output_is_labelled(client, fake_ai):
    response = post(client)
    assert "Odpowiedź AI" in response.text
    assert "Rada AI" in response.text
    assert "Model AI: GPT-6 Luna" in response.text
