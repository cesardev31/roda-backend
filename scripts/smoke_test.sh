#!/usr/bin/env bash
set -euo pipefail

API_PORT="${API_PORT:-8010}"
API_URL="http://127.0.0.1:${API_PORT}"

uv run uvicorn app.main:app --host 127.0.0.1 --port "${API_PORT}" >/tmp/roda-api-smoke.log 2>&1 &
api_pid=$!
trap 'kill "${api_pid}" 2>/dev/null || true' EXIT

for _ in {1..20}; do
  if curl -fsS "${API_URL}/health/live" >/dev/null 2>&1; then
    break
  fi
  sleep 0.25
done

curl -fsS -X POST "${API_URL}/api/v1/applications" \
  -H 'Content-Type: application/json' \
  --data '{
    "applicant": {
      "first_name": "Prueba",
      "last_name": "Roda",
      "email": "prueba@roda.co",
      "phone": "3001234567",
      "city": "Bogota"
    },
    "simulation": {
      "vehicle_type": "electric_motorcycle",
      "vehicle_value": 6500000,
      "down_payment": 1300000,
      "term_months": 24
    }
  }'
