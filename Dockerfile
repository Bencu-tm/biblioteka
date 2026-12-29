# ============================================================
#  Biblioteka — obraz aplikacji Flask
#  Budowa:  docker compose build
#  Start:   docker compose up -d
# ============================================================
FROM python:3.12-slim

# Nie zostawiaj plików .pyc i nie buforuj logów
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Najpierw same zależności — dzięki temu przy zmianie kodu
# nie instaluje się wszystkiego od nowa (cache warstw)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn==23.0.0

# Reszta projektu (venv i baza są wykluczone przez .dockerignore)
COPY . .

EXPOSE 8000

# Docker sprawdza, czy strona odpowiada; jeśli nie — kontener jest "unhealthy"
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=5 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/').status == 200 else 1)"

# Gunicorn zamiast wbudowanego serwera Flask (produkcyjnie, bez debug=True).
# 1 worker + 8 wątków: SQLite nie lubi wielu procesów piszących naraz.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "8", "app:app"]
