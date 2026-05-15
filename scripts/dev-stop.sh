#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RUN_DIR="$ROOT/.run"

kill_port_listener() {
  local port="$1"
  local pids
  pids="$(lsof -t -iTCP:"$port" -sTCP:LISTEN 2>/dev/null || true)"
  if [ -z "$pids" ]; then
    return 0
  fi
  for pid in $pids; do
    kill "$pid" 2>/dev/null || true
    echo "[dev-stop] Stopped process on port $port ($pid)"
  done
}

for svc in web api; do
  pid_file="$RUN_DIR/$svc.pid"
  if [ -f "$pid_file" ]; then
    pid="$(cat "$pid_file")"
    if kill -0 "$pid" 2>/dev/null; then
      kill "$pid" || true
      echo "[dev-stop] Stopped $svc ($pid)"
    fi
    rm -f "$pid_file"
  fi
done

# Ensure stale listeners are also cleaned up.
kill_port_listener 3000
kill_port_listener 8000
