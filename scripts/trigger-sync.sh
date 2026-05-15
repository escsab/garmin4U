#!/usr/bin/env bash
set -euo pipefail

API_URL="${API_URL:-http://127.0.0.1:8000}"
START="${START:-}"
END="${END:-}"

payload='{"start_date":null,"end_date":null}'
if [ -n "$START" ] || [ -n "$END" ]; then
  start_json="null"
  end_json="null"
  if [ -n "$START" ]; then
    start_json="\"$START\""
  fi
  if [ -n "$END" ]; then
    end_json="\"$END\""
  fi
  payload="{\"start_date\":$start_json,\"end_date\":$end_json}"
fi

curl -sS -X POST "$API_URL/api/sync/garmin" \
  -H 'Content-Type: application/json' \
  -d "$payload"
