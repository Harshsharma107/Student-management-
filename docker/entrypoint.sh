#!/bin/sh
set -e

echo "[entrypoint] Running Alembic database migrations..."
alembic -c /app/backend/alembic.ini upgrade head

echo "[entrypoint] Starting Uvicorn ASGI server..."
exec uvicorn app.main:app \
    --app-dir /app/backend \
    --host 0.0.0.0 \
    --port 8000 \
    --workers "${UVICORN_WORKERS:-2}" \
    --proxy-headers \
    --forwarded-allow-ips="*"
