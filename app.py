"""
Biblioteka — ksiegarnia online (projekt testowy).

Uruchomienie:
    pip install flask
    python app.py
    -> http://127.0.0.1:8151

Baza danych (biblioteka.db) tworzy sie automatycznie przy pierwszym starcie.
PDF-e leżą w folderze pdfs/ POZA statyką, wiec nie da sie ich pobrac
bez zalogowania — serwowane są wyłącznie przez chronioną route /pdf/<id>.
"""

import os
import secrets
import sqlite3
from functools import wraps

from flask import (Flask, abort, flash, redirect, render_template, request,
                   send_from_directory, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "biblioteka.db")
PDF_DIR = os.path.join(BASE_DIR, "pdfs")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

# ---------------------------------------------------------------- baza danych

BOOKS = [
    dict(id=1, title="Pan Tadeusz", author="Adam Mickiewicz", year=1834,
         price="29,90 zl",
         description="Ostatni zajazd na Litwie, czyli po krotce: Pelna "
                     "romantycznej pasji opowiesc o szlacheckim dworze, "
                     "zazdrosci i milosci, ktore wstrzaszaja Soplicowem i "
                     "Szlachta w okolicach Kowna i Wilna."),
    dict(id=2, title="Quo Vadis", author="Henryk Sienkiewicz", year=1896,
         price="34,90 zl",
         description="Powiesc historyczna o Rzymie za Nerona, przeplatajaca "
                     "losy chrzescijan i pogan. Klasyczna opowiesc o sile "
                     "wiary, prześladowaniu i milosci Winicjusza do Ligy."),
    dict(id=3, title="Zbrodnia i kara", author="Fiodor Dostojewski", year=1866,
         price="39,90 zl",
         description="Raskolnikow, ubogi student, dopuszcza sie zbrodni i "
                     "przez cala powiesc zmaga sie z wlasnym sumieniem. "
                     "Jedno z najwazniejszych dziel literatury swiatowej."),
    dict(id=4, title="Wielki Gatsby", author="F. Scott Fitzgerald", year=1925,
         price="32,00 zl",
         description="Cwarta dekada XX wieku, Nowy Jork, zabawy i bogactwo. "
                     "Tajemniczy Gatsby probuje odzyskac Daisy — amerykanski "
                     "mit o sukcesie, milosci i przemijaniu."),
    dict(id=5, title="Hobbit, czyli tam i z powrotem", author="J.R.R. Tolkien",
         year=1937, price="44,90 zl",
         description="Bilbo Baggins, spokojny hobbit z Shire, wyrusza w "
                     "wyprave z krasnoludami po skarb strzezony przez smoka "
                     "Smauga. Ciepla przygodowa opowiesc dla duzych i malych."),
]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            year INTEGER,
            price TEXT,
            pages INTEGER,
            description TEXT,
            cover TEXT
        );
        """
    )
    if conn.execute("SELECT COUNT(*) AS n FROM books").fetchone()["n"] == 0:
        conn.executemany(
            "INSERT INTO books (id, title, author, year, price, pages, "
            "description, cover) VALUES (:id, :title, :author, :year, "
            ":price, 3, :description, :cover)",
            [dict(b, cover=f"covers/book{b['id']}.svg") for b in BOOKS],
        )
    conn.commit()
    conn.close()


# ------------------------------------------------------------------- sesja

def login_required(view):
    """Chroni route: bez zalogowania przekierowuje na stron logowania."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def current_user():
    if "user_id" not in session:
        return None
    return get_db().execute("SELECT * FROM users WHERE id = ?",
                            (session["user_id"],)).fetchone()


def safe_next(target):
    """Tylko lokalne sciezki — nie pozwalamy przekierowywac na obce domeny."""
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return url_for("index")


# ----------------------------------------------------------------- widoki

@app.route("/")
def index():
    db = get_db()
    books = db.execute("SELECT * FROM books ORDER BY id").fetchall()
    db.close()
    return render_template("index.html", books=books, user=current_user())


@app.route("/book/<int:book_id>")
def book_details(book_id):
    db = get_db()
    book = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    db.close()
    if book is None:
        abort(404)
    return render_template("book_details.html", book=book, user=current_user())


@app.route("/pdf/<int:book_id>")
@login_required
def book_pdf(book_id):
    """Podglad PDF — dostepny wylacznie dla zalogowanych uzytkownikow."""
    db = get_db()
    book = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    db.close()
    if book is None:
        abort(404)
    filename = f"book{book_id}.pdf"
    if not os.path.exists(os.path.join(PDF_DIR, filename)):
        abort(404)
    return send_from_directory(PDF_DIR, filename, mimetype="application/pdf")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        errors = []
        if len(username) < 3:
            errors.append("Nazwa uzytkownika musi miec min. 3 znaki.")
        if "@" not in email or "." not in email:
            errors.append("Podaj poprawny adres e-mail.")
        if len(password) < 6:
            errors.append("Haslo musi miec min. 6 znakow.")
        if password != confirm:
            errors.append("Hasla nie sa identyczne.")

        db = get_db()
        if not errors:
            try:
                cur = db.execute(
                    "INSERT INTO users (username, email, password_hash) "
                    "VALUES (?, ?, ?)",
                    # pbkdf2:sha256 zamiast domyslnego scrypt — systemowy
                    # Python 3.9 na macOS nie ma hashlib.scrypt
                    (username, email,
                     generate_password_hash(password, method="pbkdf2:sha256")),
                )
                db.commit()
                session.clear()
                session["user_id"] = cur.lastrowid
                session["username"] = username
                db.close()
                flash(f"Konto utworzone. Witaj, {username}!", "success")
                return redirect(safe_next(request.args.get("next")))
            except sqlite3.IntegrityError:
                errors.append("Taka nazwa uzytkownika lub e-mail juz istnieje.")
        db.close()
        for err in errors:
            flash(err, "error")

    return render_template("register.html", user=current_user())


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ?",
                          (username,)).fetchone()
        db.close()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            flash(f"Zalogowano jako {user['username']}.", "success")
            return redirect(safe_next(request.args.get("next")))
        flash("Nieprawidlowa nazwa uzytkownika lub haslo.", "error")

    return render_template("login.html", user=current_user())


@app.route("/logout")
def logout():
    session.clear()
    flash("Wylogowano.", "success")
    return redirect(url_for("index"))


@app.route("/tytul")
def title_page():
    """Strona tytułowa — tekst edytujesz w templates/title.html."""
    return render_template("title.html", user=current_user())


@app.errorhandler(404)
def not_found(_e):
    return render_template("base.html", user=current_user(),
                           content="<h1>404 — nie znaleziono strony</h1>"
                                   "<p><a href='/'> Wroc do katalogu</a></p>"), 404


init_db()

if __name__ == "__main__":
    app.run(debug=True, port=8151)