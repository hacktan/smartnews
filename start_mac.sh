#!/bin/bash
# Serve an existing snapshot on loopback. No pipeline, API billing or remote sync.
set -euo pipefail
cd "$(dirname "$0")"
edition="$PWD/data/edition/smartnews-20261230-local.duckdb"
if [[ ! -s "$edition" ]]; then
    edition="$PWD/data/edition/smartnews-20261229-r5.duckdb"
fi
if [[ ! -s "$edition" ]]; then
    edition="$PWD/data/edition/smartnews-20261229-r4.duckdb"
fi
if [[ ! -s "$edition" ]]; then
    edition="$PWD/data/edition/smartnews-20261229-r3.duckdb"
fi
if [[ ! -s "$edition" ]]; then
    edition="$PWD/data/edition/smartnews-20261229-r2.duckdb"
fi
if [[ ! -s "$edition" ]]; then
    edition="$PWD/data/edition/smartnews-20261229.duckdb"
fi
if [[ -z "${DB_PATH:-}" && -s "$edition" ]]; then
    DB_PATH="$edition"
fi
export DB_PATH="${DB_PATH:-$PWD/smartnews.duckdb}"
if [[ ! -s "$DB_PATH" ]]; then
    echo "Set DB_PATH to an existing SmartNews DuckDB snapshot." >&2
    exit 1
fi
export DB_SYNC_ON_STARTUP=false NEXT_TELEMETRY_DISABLED=1
export NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
export CORS_ORIGINS=http://127.0.0.1:3000,http://localhost:3000
uv sync --frozen --python 3.12 --project api
if [[ ! -x frontend/node_modules/.bin/next ]]; then
    (cd frontend && npm ci --no-fund --no-audit)
fi
api/.venv/bin/python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 &
api_pid=$!
cleanup() {
    if [[ -n "${web_pid:-}" ]]; then kill "$web_pid" 2>/dev/null || true; fi
    kill "$api_pid" 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 130' INT TERM
for i in {1..60}; do
    kill -0 "$api_pid"
    if curl -fs --max-time 2 "$NEXT_PUBLIC_API_URL/health" >/dev/null; then break; fi
    sleep 1
done
curl -fsS --max-time 10 "$NEXT_PUBLIC_API_URL/api/home" >/dev/null
cd frontend
npm run build
mkdir -p .next/standalone/.next/static .next/standalone/public
cp -R .next/static/. .next/standalone/.next/static/
cp -R public/. .next/standalone/public/
HOSTNAME=127.0.0.1 PORT=3000 node .next/standalone/server.js &
web_pid=$!
wait "$web_pid"
