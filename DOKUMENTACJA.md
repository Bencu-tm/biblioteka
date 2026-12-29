# 📚 Biblioteka — dokumentacja projektu „krok po kroku"

**Co to za projekt:** księgarnia online zrobiona na Flasku (Python).
Ma: katalog 5 książek, osobne strony książek z opisem i okładką,
rejestrację i logowanie oraz **PDF-y dostępne tylko dla zalogowanych**
(najpierw zamazany podgląd + przycisk logowania, po zalogowaniu pełny PDF).

Spis treści:

1. [Technologie i struktura folderu](#1-technologie-i-struktura-folderu)
2. [Jak działa aplikacja w wielkim skrócie](#2-jak-działa-aplikacja-w-wielkim-skrócie)
3. [Krok 1 — uruchomienie i baza danych](#3-krok-1--uruchomienie-i-baza-danych)
4. [Krok 2 — katalog (strona główna)](#4-krok-2--katalog-strona-główna)
5. [Krok 3 — strona książki](#5-krok-3--strona-książki)
6. [Krok 4 — rejestracja konta](#6-krok-4--rejestracja-konta)
7. [Krok 5 — logowanie i sesja](#7-krok-5--logowanie-i-sesja)
8. [Krok 6 — ochrona PDF (serce projektu)](#8-krok-6--ochrona-pdf-serce-projektu)
9. [Krok 7 — zamazany podgląd i po co to jest](#9-krok-7--zamazany-podgląd-i-po-co-to-jest)
10. [Krok 8 — szablony, dziedziczenie i komunikaty flash](#10-krok-8--szablony-dziedziczenie-i-komunikaty-flash)
11. [Krok 9 — style (CSS)](#11-krok-9--style-css)
12. [Cały przepływ użytkownika na jednym diagramie](#12-cały-przepływ-użytkownika-na-jednym-diagramie)
13. [Słowniczek pojęć](#13-słowniczek-pojęć)
14. [Jak uruchomić i jak testować](#14-jak-uruchomić-i-jak-testować)

---

## 1. Technologie i struktura folderu

| Element | Technologia | Po co |
|---|---|---|
| Backend (logika) | **Python + Flask** | przyjmuje żądania, sprawdza logowanie, serwuje PDF-y |
| Frontend | **HTML + Jinja2** (szablony) | generuje stronę z danymi z bazy |
| Style | **CSS** (`static/style.css`) | wygląd, w tym efekt rozmazania |
| Baza danych | **SQLite** (`biblioteka.db`) | użytkownicy i książki, tworzy się sama |
| Hasła | **Werkzeug** (`pbkdf2:sha256`) | hasła zapisywane są jako hash, nigdy jawnym tekstem |

```
biblioteka/
├── app.py                  ← CAŁA logika serwera (tu najczęściej edytujesz)
├── biblioteka.db           ← baza danych (powstaje automatycznie)
├── requirements.txt        ← lista pakietów (flask)
├── README.md               ← krótki opis uruchomienia
├── DOKUMENTACJA.md         ← ten plik
├── templates/              ← szablony HTML (Jinja2)
│   ├── base.html           ← szkielet każdej strony (menu, komunikaty)
│   ├── index.html          ← katalog 5 książek
│   ├── book_details.html   ← strona książki + sekcja PDF
│   ├── login.html          ← formularz logowania
│   └── register.html       ← formularz rejestracji
├── static/
│   ├── style.css           ← style (wygląd, blur)
│   ├── covers/book1..5.svg ← okładki
│   └── previews/book1..5.svg ← zamazane podglądy PDF-a
└── pdfs/book1..5.pdf       ← PDF-y (POZA static — dostępne tylko przez logowanie)
```

**Zasada:** wszystko, co leży w `static/`, jest **publiczne** — każdy może to
pobrać, wpisując adres. Dlatego PDF-y umieściliśmy w `pdfs/`, czyli **poza**
`static/`, i serwuje je dopiero chroniona trasa (patrz krok 6).

---

## 2. Jak działa aplikacja w wielkim skrócie

Klient (przeglądarka) wysyła żądanie, Flask szuka pasującej trasy
(*route*), uruchamia funkcję i zwraca HTML:

```
Przeglądarka                     Flask (app.py)                     dane
-------------                    ------------------                 --------
GET /                     →   @app.route("/")     →  SELECT * FROM books  → index.html
GET /book/1               →   @app.route("/book/<id>") → SELECT ... WHERE id=1 → book_details.html
GET /pdf/1  (bez logina)  →   @login_required      →  redirect /login      → 302
GET /pdf/1  (po loginie)  →   @login_required OK   →  plik pdfs/book1.pdf  → %PDF-1.4
POST /register            →   walidacja + hash     →  INSERT INTO users    → redirect /
POST /login               →   sprawdzenie hasła    →  session["user_id"]=1 → redirect /
```

Każda trasa to dekorowana funkcja w `app.py`, np.:

```python
@app.route("/book/<int:book_id>")     # linia 140 — <int:book_id> to zmienna z adresu
def book_details(book_id):            # np. /book/3 → book_id = 3
    ...
```

`<int:book_id>` oznacza „fragment adresu, który jest liczbą i wpisz go do
argumentu `book_id`". Dzięki temu `/book/1`, `/book/2`… obsługuje **jedna**
funkcja.

---

## 3. Krok 1 — uruchomienie i baza danych

### Start aplikacji (`app.py`, linie 27–28)

```python
app = Flask(__name__)                                          # linia 27
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)   # linia 28
```

- `Flask(__name__)` tworzy aplikację.
- `secret_key` to **klucz do podpisania ciasteczek sesji**. Bez niego
  `session` nie działa. Losowy klucz (`secrets.token_hex(32)`) generowany
  przy starcie wystarcza do testów — po każdym restarcie serwera sesje
  „wylogowują" użytkowników (to normalne).

### Tworzenie bazy (`app.py`, linie 68–99)

```python
def init_db():                                            # linia 68
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (                 # linia 72
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,                  # nazwa unikalna
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,                    # tu leży HASH, nie hasło
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS books (...);             # linia 79
    """)
    if conn.execute("SELECT COUNT(*) AS n FROM books").fetchone()["n"] == 0:  # linia 91
        conn.executemany("INSERT INTO books ...", [...])    # wstaw 5 książek
    conn.commit()
```

- `CREATE TABLE **IF NOT EXISTS**` — tabela tworzy się tylko raz; przy
  kolejnym starcie nic nie nadpisuje.
- Warunek z linii 91: jeśli w tabeli `books` **nie ma jeszcze żadnej
  książki**, wstawiamy 5 z listy `BOOKS` (linie 32–59). Dzięki temu baza
  „sama się zapełnia" przy pierwszym uruchomieniu.
- `init_db()` wywołuje się na samym dole, przy starcie: linia 246.

### Połączenie (`app.py`, linie 62–65)

```python
def get_db():
    conn = sqlite3.connect(DB_PATH)      # otwiera plik biblioteka.db
    conn.row_factory = sqlite3.Row       # wyniki czytamy jak: row["title"]
    return conn
```

`sqlite3.Row` sprawia, że zapytanie zwraca rekordy, z których pobieramy
kolumny po nazwie: `book["title"]`, a nie `book[1]` (łatwiej do odczytania).

---

## 4. Krok 2 — katalog (strona główna)

### Trasa (`app.py`, linie 132–137)

```python
@app.route("/")                                            # linia 132
def index():
    db = get_db()
    books = db.execute("SELECT * FROM books ORDER BY id").fetchall()  # linia 135
    db.close()
    return render_template("index.html", books=books, user=current_user())
```

- `render_template("index.html", books=books, user=current_user())` renderuje
  szablon i **przekazuje do niego dwie zmienne**: listę książek oraz
  informację, kto jest zalogowany (albo `None`).
- `current_user()` (linie 116–120) sprawdza sesję i wyciąga z bazy dane
  zalogowanego użytkownika — dzięki temu menu wie, czy pokazać
  „Zaloguj się", czy „Wyloguj: nazwa".

### Szablon (`templates/index.html`)

```jinja
{% extends "base.html" %}                     {# dziedziczy szkielet z base #}
{% block content %}
<header class="page-header">
  <h1>Katalog książek</h1>
  <p class="subtitle">Mamy w ofercie {{ books|length }} tytułów...</p>  {# 5 #}
</header>

<section class="book-grid">
  {% for book in books %}                     {# pętla po 5 książkach #}
  <article class="book-card">
    <a href="{{ url_for('book_details', book_id=book.id) }}">
      <img class="cover" src="{{ url_for('static', filename=book.cover) }}" ...>
    </a>
    <h2><a href="{{ url_for('book_details', book_id=book.id) }}">{{ book.title }}</a></h2>
    <p class="author">{{ book.author }} · {{ book.year }}</p>
    <p class="price">{{ book.price }}</p>
  </article>
  {% endfor %}
</section>
{% endblock %}
```

Co tu się dzieje:

- `{% for book in books %}` — pętla: dla każdej książki z bazy generuje kartę.
- `{{ book.title }}` — wstawia wartość z bazy do HTML.
- **`url_for('book_details', book_id=book.id)`** —Flask sam zbuduje adres
  `/book/1`, `/book/2`… To bezpieczniejsze niż pisanie ścieżek na sztywno:
  jeśli zmienisz trasę w `app.py`, szablony nie przestaną działać.
- `url_for('static', filename=book.cover)` → `/static/covers/book1.svg`.
- `books|length` to filtr Jinja — po prostu liczba elementów listy.

---

## 5. Krok 3 — strona książki

### Trasa (`app.py`, linie 140–147)

```python
@app.route("/book/<int:book_id>")                         # linia 140
def book_details(book_id):
    db = get_db()
    book = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()  # 143
    db.close()
    if book is None:                                      # linia 145
        abort(404)                                        # nie ma takiej książki → błąd 404
    return render_template("book_details.html", book=book, user=current_user())
```

- `WHERE id = ?` + `(book_id,)` — **parametryzowane zapytanie**. `?` jest
  podmieniane na wartość, a nigdy nie „wbijane" jako tekst do SQL. To
  chroni przed **SQL injection** (wstrzykiwaniem zapytań).
- `abort(404)` — jeśli książki nie ma, Flask zwraca stronę błędu
  (obsługę 404 masz w linii 239).

### Szablon (`templates/book_details.html`, linie 22–35) — tu dzieje się magia

```jinja
{% if user %}                                             {# linia 22: zalogowany? #}
  <p class="pdf-ok">✅ Jesteś zalogowany jako {{ user.username }} — oglądasz pełny PDF (3 strony).</p>
  <iframe class="pdf-frame"
          src="{{ url_for('book_pdf', book_id=book.id) }}"></iframe>   {# linia 24 #}
{% else %}                                                {# linia 25: NIEzalogowany #}
  <div class="pdf-locked">
    <img class="pdf-blurred"
         src="{{ url_for('static', filename='previews/book' ~ book.id ~ '.svg') }}"> {# 27 #}
    <div class="pdf-lock-overlay">
      <p class="lock-icon">🔒</p>
      <p>Treść PDF dostępna tylko dla zalogowanych użytkowników.</p>
      <a class="btn btn-primary"
         href="{{ url_for('login', next=request.path ...) }}">Zaloguj się, aby zobaczyć PDF</a>  {# 31 #}
      <p class="lock-hint">Nie masz konta? <a href="{{ url_for('register') }}">Zarejestruj się</a></p>
    </div>
  </div>
{% endif %}
```

Dwie gałęzie:

1. **`{% if user %}`** — użytkownik zalogowany → pokazujemy `<iframe>` z
   adresem `/pdf/1`. Przeglądarka pobiera PDF **z ciasteczkiem sesji**,
   więc Flask go wpuści.
2. **`{% else %}`** — niezalogowany → zamazany obrazek (`img.pdf-blurred`)
   + ciemna nakładka z kłódką i przyciskiem do logowania.
   Obrazek pochodzi z `static/previews/` (publiczny, ale to tylko
   rozmyta zapowiedź — nie da się z niego odczytać treści).

`next=request.path` w linii 31 — do adresu logowania dokładamy, **skąd**
przyszedł użytkownik (np. `/book/1`), żeby po zalogowaniu wrócił dokładnie
tam, gdzie był.

Znak `~` w linii 27 to w Jinji **sklejanie tekstów**:
`'previews/book' ~ book.id ~ '.svg'` → `previews/book1.svg`.

---

## 6. Krok 4 — rejestracja konta

### Trasa (`app.py`, linie 165–207)

```python
@app.route("/register", methods=["GET", "POST"])          # linia 165
def register():
    if request.method == "POST":                          # linia 167 — dopiero gdy ktoś wysłał formularz
        username = request.form.get("username", "").strip()   # 168
        email    = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm  = request.form.get("confirm", "")

        errors = []                                       # linia 173 — lista błędów
        if len(username) < 3:
            errors.append("Nazwa uzytkownika musi miec min. 3 znaki.")
        if "@" not in email or "." not in email:
            errors.append("Podaj poprawny adres e-mail.")
        if len(password) < 6:
            errors.append("Haslo musi miec min. 6 znakow.")
        if password != confirm:
            errors.append("Hasla nie sa identyczne.")
        ...
```

Dlaczego `methods=["GET", "POST"]`? Ta sama trasa obsługuje **dwa** przypadki:

- **GET** (ktoś wchodzi na `/register`) → na końcu (linia 207) renderuje
  pusty formularz,
- **POST** (ktoś kliknął „Utwórz konto") → `request.method == "POST"` i
  zaczyna się walidacja + zapis.

### Zapis do bazy i hash hasła (linie 184–202)

```python
        if not errors:                                    # linia 184 — tylko gdy brak błędów
            try:
                cur = db.execute(
                    "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                    (username, email,
                     generate_password_hash(password, method="pbkdf2:sha256")),  # 192
                )
                db.commit()                               # linia 194 — TRWAŁY zapis
                session.clear()                           # linia 195
                session["user_id"] = cur.lastrowid        # linia 196 — od razu zaloguj
                session["username"] = username
                db.close()
                flash(f"Konto utworzone. Witaj, {username}!", "success")   # 199
                return redirect(safe_next(request.args.get("next")))       # 200
            except sqlite3.IntegrityError:                # linia 201
                errors.append("Taka nazwa uzytkownika lub e-mail juz istnieje.")
```

Kluczowe rzeczy:

- **`generate_password_hash(...)`** — hasło nigdy nie trafia do bazy w
  formie czytelnej. Powstaje z niego jednokierunkowy skrót (hash). Gdyby
  ktoś wykradł bazę, zobaczy tylko ciąg znaków typu
  `pbkdf2:sha256:260000$...$x9K...`, z którego nie odtworzy hasła.
  Przy logowaniu Werkzeug **ponownie haszuje** wpisane hasło i porównuje
  skróty (`check_password_hash`).
  - `method="pbkdf2:sha256"` wymusiłem, bo na tym Macu systemowy Python
    3.9 nie ma `hashlib.scrypt` (domyślna metoda nowszego Werkzeuga) —
    bez tego rejestracja rzucała błąd 500.
- **`session["user_id"] = cur.lastrowid`** — `cur.lastrowid` to numer ID
  nowo wstawionego wiersza. Zapisujemy go w sesji, czyli **rejestracja
  od razu loguje** użytkownika.
- **`db.commit()`** — SQLite dopóki nie wywołasz `commit()`, traktuje zmiany
  jako „w tle"; bez tego po restarcie dane by zniknęły.
- **`except sqlite3.IntegrityError`** — naruszenie ograniczenia `UNIQUE`
  z tabeli (ktoś podał zajętą nazwę). Zamiast crasha — ładny komunikat.
- **`safe_next(...)`** — sprawdza, czy po rejestracji można przekierować
  podany adres (patrz niżej).

### Walidacja i komunikaty (linie 203–207)

```python
        db.close()
        for err in errors:                                # linia 204
            flash(err, "error")                           # każdy błąd jako osobny komunikat
    return render_template("register.html", user=current_user())   # 207
```

Jeśli są błędy, formularz renderuje się ponownie, a `flash()` wstawia
komunikaty, które `base.html` wyświetli na górze strony (patrz krok 10).

### Bezpieczne przekierowanie (`app.py`, linie 123–127)

```python
def safe_next(target):
    """Tylko lokalne sciezki — nie pozwalamy przekierowywac na obce domeny."""
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return url_for("index")
```

Adres `next` przychodzi z URL-a, więc mógłby być podstawiony przez
napastnika (`/login?next=https://zla-domena.pl`). Warunek dopuszcza tylko
ścieżki **zaczynające się od `/` i nie od `//`** (czyli wyłącznie naszą
własną stronę), w innym wracamy do katalogu. To klasyczna ochrona przed
*open redirect*.

---

## 7. Krok 5 — logowanie i sesja

### Trasa (`app.py`, linie 210–229)

```python
@app.route("/login", methods=["GET", "POST"])             # linia 210
def login():
    if request.method == "POST":                          # linia 212
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ?",
                          (username,)).fetchone()         # linie 217–218
        db.close()

        if user and check_password_hash(user["password_hash"], password):   # 221
            session.clear()                               # wyczyść stare dane sesji
            session["user_id"] = user["id"]               # linia 223 — JESTEŚ ZALOGOWANY
            session["username"] = user["username"]
            flash(f"Zalogowano jako {user['username']}.", "success")
            return redirect(safe_next(request.args.get("next")))   # 226
        flash("Nieprawidlowa nazwa uzytkownika lub haslo.", "error")  # 227

    return render_template("login.html", user=current_user())       # 229
```

Dlaczego linia 221 ma `user **and** check_password_hash(...)`?

- `user` — jeśli `None` (nie ma takiej nazwy), warunek od razu odpada.
  Ważna kolejność: **najpierw sprawdzamy, czy użytkownik istnieje, dopiero
  potem hasło**, bo `check_password_hash` wymaga zapisanego hasha.
- `check_password_hash(...)` haszuje podane hasło tym samym algorytmem i
  porównuje z zapisanym. Hasła jawnie w bazie nie ma.

**Sesja** to po stronie serwera słownik danych przypięty do ciasteczka
(cookie z losowym ID, podpisanego `secret_key`). Flask automatycznie
dokleja to ciasteczko do każdego żądania — dlatego wie, że to wciąż ten
sam, zalogowany użytkownik.

### Wylogowanie (`app.py`, linie 232–236)

```python
@app.route("/logout")
def logout():
    session.clear()                                       # usuwa wszystko z sesji
    flash("Wylogowano.", "success")
    return redirect(url_for("index"))
```

`session.clear()` = „wymazujemy dane logowania". Od tej chwili kolejne
żądania nie mają `user_id`, więc trasy z `@login_required` znów blokują.

---

## 8. Krok 6 — ochrona PDF (serce projektu)

### Dekorator (`app.py`, linie 104–113)

```python
def login_required(view):                                 # linia 104
    """Chroni route: bez zalogowania przekierowuje na stron logowania."""

    @wraps(view)                                          # zachowuje nazwę/manifest funkcji
    def wrapped(*args, **kwargs):                         # linia 108
        if "user_id" not in session:                      # linia 109 — brak sesji?
            return redirect(url_for("login", next=request.path))   # 110
        return view(*args, **kwargs)                      # zalogowany → odpal właściwą funkcję
    return wrapped
```

To **dekorator** — wzorzec „opakuj funkcję i dodaj zachowanie przed nią".

- `view` to oryginalna funkcja trasy (`book_pdf`).
- `wrapped` to nowa funkcja: najpierw testuje sesję, a dopiero potem
  wywołuje oryginał.
- `@wraps(view)` kopiuje metadane (nazwę, dokumentację), żeby Flask nie
  zgłupiał, która trasa do czego należy.
- `next=request.path` — zapamiętaj, na jaki PDF użytkownik chciał wejść.

Bez tego dekoratora **każdy** mógłby otworzyć `/pdf/1` i pobrać plik.

### Chroniona trasa (`app.py`, linie 150–162)

```python
@app.route("/pdf/<int:book_id>")                          # linia 150
@login_required                                           # linia 151 ← TU jest blokada
def book_pdf(book_id):
    db = get_db()
    book = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    db.close()
    if book is None:
        abort(404)
    filename = f"book{book_id}.pdf"                       # linia 159 np. book1.pdf
    if not os.path.exists(os.path.join(PDF_DIR, filename)):
        abort(404)                                        # brak pliku na dysku → 404
    return send_from_directory(PDF_DIR, filename,
                               mimetype="application/pdf")   # linia 162
```

- Kolejność dekoratorów ma znaczenie: najpierw `@app.route` **rejestruje**
  trasę, potem `@login_required` **opakowuje** funkcję. Gdyby było odwrotnie,
  Flask zobaczyłby opakowaną funkcję bez reguły adresowej.
- `send_from_directory(PDF_DIR, ...)` wysyła plik z folderu `pdfs/`
  (a **nie** ze `static/`) z nagłówkiem `Content-Type: application/pdf`,
  więc przeglądarka otworzy go swoim wbudowanym czytnikiem.
- `os.path.exists(...)` — kontrola, czy plik faktycznie leży na dysku
  (gdyby go brakowało, zamiast błędu serwera zwracamy 404).

### Dlaczego PDF-y są w `pdfs/`, a nie w `static/`

| Gdzie leży plik | Kto go może pobrać |
|---|---|
| `static/x.pdf` | **każdy** — wystarczy wejść na `/static/x.pdf` |
| `pdfs/x.pdf` + `@login_required` | tylko zalogowany (Flask nawet nie zna publicznego adresu do tego folderu) |

Gdyby PDF był w `static/`, cała blokada byłaby fikcją — wystarczyłoby
wpisać adres w pasek przeglądarki. To najczęstszy błąd przy tego typu
projektach.

---

## 9. Krok 7 — zamazany podgląd i po to jest

Niezalogowany użytkownik ma **widzieć, że PDF istnieje** (zachęta do
logowania), ale **nie móc go przeczytać**. Rozwiązanie: osobny, publiczny
obrazek strony pierwszej + efekt rozmazania w CSS.

### Obrazek podglądu

`static/previews/book1.svg` to stworzony na sztywno obraz strony PDF
(biały arkusz, tytuł, kreski zamiast tekstu). To tylko **zapowiedź**, nie
prawdziwy dokument.

### Rozmycie w CSS (`static/style.css`)

```css
.pdf-blurred {
  display: block; width: 100%; height: 460px; object-fit: cover;
  filter: blur(7px) grayscale(20%);   /* ← ROZMYCIE */
  transform: scale(1.04);             /* przeskalowanie, żeby krawędzie rozmycia nie wystawały */
  user-select: none;
  pointer-events: none;               /* nie da się „złapać" oryginału myszką */
}

.pdf-lock-overlay {                   /* ciemna nakładka z przyciskiem */
  position: absolute; inset: 0;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  background: rgba(20, 18, 16, .55);
  color: #fff;
}
```

- `filter: blur(7px)` — rozmywa obraz; w połączeniu z ciemną nakładką
  (`rgba(...)`) treści nie da się odczytać.
- `.pdf-lock-overlay` jest `position: absolute; inset: 0` — czyli
  **nałożone na całą ramkę** podglądu, więc zasłania obrazek i blokuje
  kliknięcia w niego.
- Efekt wizualny (ekran „przed logowaniem") widzisz na zrzucie
  `screenshots/1-zamazany-pdf.png`.

Po zalogowaniu ten cały blok `pdf-locked` **znika**, bo w szablonie jest
w gałęzi `{% else %}` — a Flask renderuje gałąź `{% if user %}` z
`<iframe>` (patrz krok 3, linie 22–24 szablonu).

---

## 10. Krok 8 — szablony, dziedziczenie i komunikaty flash

### `templates/base.html` — szkielet każdej strony

```jinja
<nav class="navbar">
  <a class="brand" href="{{ url_for('index') }}">📚 Biblioteka</a>
  <div class="nav-links">
    <a href="{{ url_for('index') }}">Katalog</a>
    {% if user %}                                   {# zalogowany #}
      <span class="nav-user">Zalogowano: <strong>{{ user.username }}</strong></span>
      <a class="btn btn-outline" href="{{ url_for('logout') }}">Wyloguj</a>
    {% else %}                                      {# gość #}
      <a href="{{ url_for('login') }}">Zaloguj się</a>
      <a class="btn btn-outline" href="{{ url_for('register') }}">Załóż konto</a>
    {% endif %}
  </div>
</nav>

<main class="container">
  {% with messages = get_flashed_messages(with_categories=true) %}   {# komunikaty #}
    {% if messages %}
      {% for category, message in messages %}
        <div class="flash flash-{{ category }}">{{ message }}</div>  {# np. flash-success #}
      {% endfor %}
    {% endif %}
  {% endwith %}

  {% block content %}{% endblock %}                 {# tu wstawia się dany szablon #}
</main>
```

- **Dziedziczenie:** `index.html`, `login.html` itd. zaczynają się od
  `{% extends "base.html" %}` i wypełniają tylko `{% block content %}`.
  Menu, stopka i komunikaty są więc napisane **raz** i obecne wszędzie.
- **`{% block title %}`** zmienia tytuł karty przeglądarki.
- **Flash** to „jednorazowe" wiadomości: `flash("...", "success")` zapisuje
  je w sesji, a `get_flashed_messages(with_categories=true)` wyciąga i
  **usuwa** je przy następnym renderze — dlatego komunikat pokazuje się
  tylko raz. Kategoria (`success` / `error`) trafia do klasy CSS
  `flash-success` / `flash-error`, stąd kolorowanie.

### Formularz logowania (`templates/login.html`)

```jinja
<form method="post" action="{{ url_for('login', next=request.args.get('next')) }}">
  <label for="username">Nazwa użytkownika</label>
  <input id="username" name="username" type="text" required autofocus>
  <label for="password">Hasło</label>
  <input id="password" name="password" type="password" required>
  <button class="btn btn-primary btn-block" type="submit">Zaloguj się</button>
</form>
```

- `method="post"` → trasa dostaje `request.method == "POST"`.
- **`name="username"`** — to od tego atrybutu zależy, czy
  `request.form.get("username")` cokolwiek znajdzie! Jeśli `name`
  brakuje, pole jest ignorowane (częsty błąd).
- `action` dokleja `?next=...`, żeby po zalogowaniu wrócić tam, skąd
  przyszedł użytkownik.

---

## 11. Krok 9 — style (CSS)

Najważniejsze fragmenty `static/style.css`:

```css
:root {                                  /* zmienne — kolory zdefiniowane raz */
  --bg: #f6f3ec;  --card: #fff;  --ink: #22201c;
  --accent: #7b3f2e; --border: #e4ddd0;
}

.book-grid {                             /* katalog: siatka kart */
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(190px, 1fr));
  gap: 24px;
}
.book-card:hover { transform: translateY(-4px);   /* uniesienie karty na hover */
                   box-shadow: 0 10px 24px rgba(0,0,0,.10); }

.pdf-frame { width: 100%; height: 780px;  /* ramka z czytnikiem PDF po loginie */
             border: 1px solid var(--border); border-radius: 8px; }

.flash-success { background: #e4f3ea; color: var(--ok);   /* zielony komunikat */ }
.flash-error   { background: #fbe7e4; color: var(--err);  /* czerwony komunikat */ }
```

- `:root` + `var(--accent)` — kolory zmieniasz **w jednym miejscu**, a
  działają w całym pliku.
- Klasa `pdf-blurred` (blur) opisana jest w kroku 7.
- Nazwy klas w CSS muszą **pasować** do `class="..."` w szablonach —
  np. `<div class="flash flash-success">` ← klasy są dwie, więc styl
  bierze się z `.flash-success`.

---

## 12. Cały przepływ użytkownika na jednym diagramie

```
[ / ]  Katalog — 5 kart
  │ klik „Zobacz szczegóły"
  ▼
[ /book/1 ]  book_details(book_id=1)
  │  SELECT * FROM books WHERE id = 1
  │
  ├─ zalogowany?  TAK ─→ <iframe src="/pdf/1">
  │                         │
  │                         ▼
  │                    GET /pdf/1  ─ @login_required: sesja OK ─→ send_from_directory(pdfs/book1.pdf)
  │
  └─ NIE ─→ zamazany obrazek + nakładka 🔒
              │ klik „Zaloguj się, aby zobaczyć PDF"
              ▼
         [ /login?next=/book/1 ]  GET → formularz
              │ POST (username, password)
              ▼
         login(): check_password_hash → session["user_id"]=1
              │
              ├─ złe hasło → flash(error) → formularz ponownie
              └─ dobre → redirect(/book/1)   ← wraca dzięki parametrowi next
                                    │
                                    ▼
                          [ /book/1 ] teraz {% if user %} → pełny PDF (3 strony)

Brak konta?  [ /register?next=/book/1 ]
   GET  → formularz
   POST → walidacja → generate_password_hash → INSERT INTO users → commit
         → session["user_id"] = nowe ID (auto-logowanie)
         → redirect(next)

[ /logout ] → session.clear() → redirect(/) → PDF znowu zamazany
```

---

## 13. Słowniczek pojęć

| Pojęcie | Znaczenie |
|---|---|
| **trasa / route** | adres URL + funkcja, która go obsługuje (`@app.route`) |
| **sesja** | dane „zalogowanego użytkownika" trzymane na serwerze, powiązane z ciasteczkiem |
| **ciasteczko (cookie)** | mały plik, który przeglądarka dokleja do każdego żądania |
| **hash hasła** | jednokierunkowy skrót hasła — nie da się go odwrócić do postaci „tajnehaslo" |
| **dekorator** | funkcja opakowująca inną (`@login_required`) |
| **commit** | zatwierdzenie zmian w bazie danych (inaczej są tylko „w pamięci") |
| **SQL injection** | wstrzykiwanie własnych poleceń SQL → ochrona przez zapytania parametryzowane (`?`) |
| **open redirect** | przekierowanie użytkownika na obcą stronę → ochrona przez `safe_next()` |
| **render_template** | wstawienie danych do szablonu HTML i zwrócenie wyniku |
| **flash** | jednorazowy komunikat pokazywany na następnej stronie |
| **static vs pdfs** | `static/` = publiczny; `pdfs/` = serwowane wyłącznie przez chronioną trasę |
| **404 / 302 / 500** | brak strony / przekierowanie / błąd serwera |

---

## 14. Jak uruchomić i jak testować

### Uruchomienie

```bash
cd ~/Desktop/biblioteka
source venv/bin/activate     # wirtualne środowisko z zainstalowanym flaskiem
python app.py                # -> http://127.0.0.1:5000
```

Port zmieniasz w `app.py`, ostatnia linia (249):

```python
app.run(debug=True, port=5000)     # zmień 5000 na np. 8080
```

`debug=True` = serwer sam się przeładowuje po zapisaniu `app.py` i pokazuje
błędy w przeglądarce (na produkcję wyłącz!).

### Scenariusz testowy (ręczny)

1. Wejdź na `/` → widzisz 5 książek.
2. Kliknij książkę → opis, okładka, **zamazany PDF** + przycisk logowania.
3. Spróbuj otworzyć w nowej karcie `http://127.0.0.1:5000/pdf/1` →
   **przekierowanie na `/login?next=/pdf/1`** (to dowód ochrony).
4. Kliknij „Załóż konto" → wypełnij → po rejestracji jesteś na stronie
   książki i widzisz **pełny 3-stronicowy PDF**.
5. „Wyloguj" → PDF znów jest zamazany.

### Test ochrony z terminala

```bash
curl -sI http://127.0.0.1:5000/pdf/1 | head -1     # HTTP/1.1 302
```

### Konta testowe (jeśli baza nie jest pusta)

| Login | Hasło |
|---|---|
| `tester` | `sekret123` |
| `student1` | `haslotestowe1` |

Chcesz czysty start? Usuń `biblioteka.db` — baza i 5 książek stworzą się
od nowa przy najbliższym uruchomieniu.

### Zrzuty ekranu

- `screenshots/1-zamazany-pdf.png` — widok przed logowaniem (blur + 🔒)
- `screenshots/2-pelny-pdf-po-logowaniu.png` — widok po zalogowaniu
- `screenshots/3-katalog.png` — katalog

---

### Podsumowanie — cztery rzeczy, które warto zapamiętać

1. **Flask = trasy + szablony.** Każda strona to funkcja w `app.py`
   z dekoratorem `@app.route`, która zwraca `render_template(...)`.
2. **Baza sama się tworzy** (`init_db()`), a książki wstawiają się tylko
   przy pustej tabeli (`IF NOT EXISTS` + warunek z linii 91).
3. **Hasła to hashe** (`generate_password_hash` / `check_password_hash`),
   a sesja trzyma tylko `user_id`.
4. **Ochrona PDF = dekorator `@login_required` + plik POZA `static/`.**
   Zamazany podgląd to osobny, publiczny obrazek z efektem `blur()` w CSS,
   który znika po zalogowaniu dzięki warunkowi `{% if user %}` w szablonie.