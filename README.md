# Analizator wiadomości od klientów (Python)

AI czyta wiadomości od klientów sklepu i mówi, co poprawić w produktach. Strona pokazuje listę
produktów: dlaczego klienci piszą i co zmienić. Obok można dodać własną wiadomość. Gdy inny powód
wyjdzie na prowadzenie, AI pisze dla produktu nową radę.

Demo na fikcyjnych danych: 12 produktów, 72 wiadomości.

![Strona główna](docs/zrzut.png)

## Uruchomienie

Wymagany Python 3.11 lub nowszy.

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows; na macOS i Linuksie: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # i wpisz klucz API; na macOS i Linuksie: cp
uvicorn app.main:app --reload
```

Strona działa na `http://127.0.0.1:8000`.

Testy, bez łączenia się z modelem AI:

```bash
pip install -r requirements-dev.txt
pytest
```

## Model AI

Strona używa `gpt-6-luna` z OpenAI (`reasoning_effort: none`, odpowiedź wymuszona schematem JSON).
Klucz jest w zmiennej `OPENAI_API_KEY`. Nazwa w stopce strony to stała `MODEL_LABEL` w `app/config.py`.
Pozostałe zmienne opisuje `.env.example`.

## Co się dzieje po kliknięciu „Analizuj wiadomość”

1. `app.js` wysyła formularz do `POST /`.
2. `main.py` sprawdza dane i limit zapytań.
3. `ai.py` pyta model o powód, uzasadnienie i radę dla tej wiadomości.
4. `analytics.py` liczy powody dla produktu. To zwykły kod, bez AI. Powód zostaje głównym,
   gdy ma więcej wiadomości niż dotychczasowy; remis niczego nie zmienia.
5. Jeśli główny powód się zmienił, `ai.py` prosi model o nową radę dla całego produktu.
6. Jinja2 składa stronę, a `app.js` podmienia jej fragmenty bez przeładowania.

Rady widoczne na starcie AI napisało wcześniej (`python -m scripts.generate_advice`). Są zapisane
w `data/advice.json`, więc strona otwiera się bez pytania modelu.

## Pliki

```
app/
  main.py               serwer FastAPI: GET / i POST /
  config.py             ustawienia ze zmiennych środowiskowych
  ai.py                 prompty i jedyne miejsce, które łączy się z modelem
  analytics.py          liczenie powodów i wybór głównego
  fallback_advice.py    rady zapasowe, gdy AI nie napisze nowej
  models.py             typy danych i stan sesji
  data.py               wczytanie danych demo
  rate_limit.py         limit zapytań na adres IP
  templates/index.html  cała strona (Jinja2)
  static/               style.css, app.js, ikona i font
data/                   wiadomości, rady i przykłady
scripts/                generate_advice.py: AI pisze rady startowe do data/advice.json
tests/                  testy (pytest)
```

## Stan i bezpieczeństwo

- Serwer nie zapisuje dodanych wiadomości. Są w ukrytym polu formularza, a odświeżenie strony
  przywraca dane demo. Pole jest walidowane przy każdym zapytaniu.
- Klucz API jest tylko na serwerze, w pliku `.env`, którego nie ma w repozytorium.
- Limit wynosi 100 analiz na 10 minut na adres IP. Licznik jest w pamięci procesu, co wystarcza
  dla dema na jednym serwerze.

---

Projekt demonstracyjny, dane fikcyjne. Filip Majchrzak
