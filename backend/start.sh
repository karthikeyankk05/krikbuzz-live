#!/usr/bin/env sh
# Production start: apply migrations, then run exactly ONE worker (the live hub is in memory).
set -e
alembic upgrade head
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --workers 1 \
  --ws-max-size 4096 --proxy-headers --forwarded-allow-ips='*'
