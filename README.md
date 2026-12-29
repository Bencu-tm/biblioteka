# Biblioteka — księgarnia online (projekt testowy)

Flask + SQLite: katalog 5 książek, rejestracja, logowanie i podgląd PDF
dostępny **tylko dla zalogowanych**.

## Uruchomienie

```bash
cd biblioteka
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Serwer startuje na <http://127.0.0.1:5000>.
Baza `biblioteka.db` (użytkownicy + książki) tworzy się automatycznie przy pierwszym uruchomieniu.

## Co jest w środku

```
biblioteka/
├── app.py                 # cała logika: sesje, logowanie, ochrona PDF
├── requirements.txt
├── templates/
│   ├── base.html          # szkielet + nawigacja + komunikaty flash
│   ├── index.html         # katalog 5 książek
│   ├── book_details.html  # opis + okładka + podgląd PDF (zamazany / pełny)
│   ├── login.html
│   └── register.html
├── static/
│   ├── style.css
│   ├── covers/book1..5.svg    # okładki
│   └── previews/book1..5.svg  # zamazane podglądy strony 1 (bez logowania)
└── pdfs/book1..5.pdf          # 3-stronicowe PDF-y (POZA statyką!)
```

## Jak działa ochrona PDF

- `pdfs/` leży **poza** `static/`, więc nie da się go pobrać wpisując adres w przeglądarce.
- Route `GET /pdf/<id>` ma dekorator `@login_required` — bez sesji zwraca `302` na `/login?next=/pdf/<id>`.
- Na stronie książki niezalogowany widzi **zamazany podgląd** (obrazek + filtr CSS `blur`) i przycisk „Zaloguj się, aby zobaczyć PDF”.
- Po zalogowaniu przycisk znika, a PDF (3 strony) wyświetla się w `<iframe>`.

## Test ręczny w 20 sekund

1. Wejdź na `/` → widzisz 5 książek.
2. Kliknij książkę → opis + okładka + zamazany PDF + przycisk logowania.
3. Kliknij przycisk → `/login?next=/book/1` → „Zarejestruj się” → konto.
4. Po zalogowaniu wracasz na stronę książki i czytasz 3-stronicowy PDF.
5. „Wyloguj” → PDF znów jest zamazany.

Sprawdzenie ochrony w terminalu:

```bash
curl -sI http://127.0.0.1:5000/pdf/1 | head -1   # HTTP/1.1 302 FINDING
```