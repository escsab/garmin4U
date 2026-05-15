#!/usr/bin/env bash
set -euo pipefail

check_http() {
  local name="$1"
  local url="$2"
  if curl -sf "$url" >/dev/null 2>&1; then
    echo "$name: healthy ($url)"
  else
    echo "$name: not reachable ($url)"
  fi
}

check_http "api" "http://127.0.0.1:8000/healthz"
check_http "web" "http://127.0.0.1:3000"
