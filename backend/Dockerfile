
# syntax=docker/dockerfile:1

# Build stage
FROM python:3.12-slim AS build

RUN pip install --no-cache-dir uv
WORKDIR /app

COPY pyproject.toml uv.lock ./

RUN uv sync --no-dev \
    && .venv/bin/python -c "import httpx; import firebase_admin; print('Runtime dependency check passed')"

# Runtime stage
FROM python:3.12-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

RUN useradd --system --uid 10001 kobiq

COPY --from=build /app/.venv ./.venv
COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./

USER kobiq
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/live', timeout=2)"

# TEMPORARY: migrate database before starting the application
CMD ["/bin/sh", "-c", "alembic upgrade head && exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000 --no-access-log"]
