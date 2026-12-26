# syntax=docker/dockerfile:1
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Dependensi sistem untuk psycopg/postgresql & kompilasi ringan
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
RUN pip install --upgrade pip && pip install .

# Copy source code server dan migrasi
COPY alembic.ini ./
COPY migrations/ ./migrations/
COPY server/ ./server/

# Non-root user untuk keamanan produksi
RUN useradd -m -u 1000 mngerp && chown -R mngerp:mngerp /app
USER mngerp

EXPOSE 8000
CMD ["uvicorn", "server.main:app", "--host", "0.0.0.0", "--port", "8000"]
