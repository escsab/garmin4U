#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
API_DIR="$ROOT/apps/api"
WEB_DIR="$ROOT/apps/web"
RUN_DIR="$ROOT/.run"

mkdir -p "$RUN_DIR"

# Kill stale listeners from previous runs (including servers not tracked in .run/*.pid).
"$ROOT/scripts/dev-stop.sh" >/dev/null 2>&1 || true

cleanup_on_error() {
  for svc in web api; do
    pid_file="$RUN_DIR/$svc.pid"
    if [ -f "$pid_file" ]; then
      pid="$(cat "$pid_file")"
      if kill -0 "$pid" 2>/dev/null; then
        kill "$pid" || true
      fi
      rm -f "$pid_file"
    fi
  done
}

run_detached() {
  if command -v setsid >/dev/null 2>&1; then
    nohup setsid "$@" < /dev/null
  else
    nohup "$@" < /dev/null
  fi
}

if [ ! -d "$API_DIR/.venv" ]; then
  echo "[dev-up] Creating backend venv..."
  python3 -m venv "$API_DIR/.venv"
fi

source "$API_DIR/.venv/bin/activate"

echo "[dev-up] Installing backend deps..."
pip install -r "$API_DIR/requirements.txt"

if [ ! -d "$WEB_DIR/node_modules" ]; then
  echo "[dev-up] Installing frontend deps..."
  (cd "$WEB_DIR" && npm install)
fi

if [ "${SEED_ON_BOOT:-1}" = "1" ]; then
  echo "[dev-up] Running seed..."
  if ! (
    cd "$API_DIR"
    PYTHONPATH=. python3 scripts/seed_demo.py
  ); then
    echo "[dev-up] Seed failed. Continuing startup so you can run auth/sync manually."
  fi
else
  echo "[dev-up] Seed skipped (SEED_ON_BOOT=$SEED_ON_BOOT)"
fi

echo "[dev-up] Starting API on 127.0.0.1:8000"
(
  cd "$API_DIR"
  source .venv/bin/activate
  run_detached uvicorn app.main:app --host 127.0.0.1 --port 8000 > "$RUN_DIR/api.log" 2>&1 &
  echo $! > "$RUN_DIR/api.pid"
)

echo "[dev-up] Starting Web on 127.0.0.1:3000"
(
  cd "$WEB_DIR"
  run_detached npm run dev -- --hostname 127.0.0.1 --port 3000 > "$RUN_DIR/web.log" 2>&1 &
  echo $! > "$RUN_DIR/web.pid"
)

wait_for() {
  local name="$1"
  local url="$2"
  local attempts=30
  local i
  for i in $(seq 1 "$attempts"); do
    if curl -sf "$url" >/dev/null 2>&1; then
      echo "[dev-up] $name is healthy"
      return 0
    fi
    sleep 1
  done
  return 1
}

if ! wait_for "API" "http://127.0.0.1:8000/healthz"; then
  echo "[dev-up] API failed to boot. Last log lines:"
  tail -n 60 "$RUN_DIR/api.log" || true
  cleanup_on_error
  exit 1
fi

if ! wait_for "Web" "http://127.0.0.1:3000"; then
  echo "[dev-up] Web failed to boot. Last log lines:"
  tail -n 60 "$RUN_DIR/web.log" || true
  cleanup_on_error
  exit 1
fi

if ! kill -0 "$(cat "$RUN_DIR/api.pid")" 2>/dev/null; then
  echo "[dev-up] API process exited unexpectedly after startup."
  tail -n 80 "$RUN_DIR/api.log" || true
  cleanup_on_error
  exit 1
fi

if ! kill -0 "$(cat "$RUN_DIR/web.pid")" 2>/dev/null; then
  echo "[dev-up] Web process exited unexpectedly after startup."
  tail -n 80 "$RUN_DIR/web.log" || true
  cleanup_on_error
  exit 1
fi

echo "[dev-up] Services started"
echo "  Web: http://127.0.0.1:3000"
echo "  API: http://127.0.0.1:8000/healthz"
echo "  Logs: $RUN_DIR/api.log and $RUN_DIR/web.log"
