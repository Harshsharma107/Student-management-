#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${1:-http://localhost:8000}"

echo "=== Checking Liveness (/health) ==="
curl -fsS "${BASE_URL}/health" | python3 -m json.tool

echo ""
echo "=== Checking Readiness (/ready) ==="
curl -i -s "${BASE_URL}/ready"
echo ""

echo "=== Checking Prometheus Metrics (/metrics sample) ==="
curl -fsS "${BASE_URL}/metrics" | grep -E "^(sms_database_up|sms_students_total|sms_http_requests_total)" | head -n 15
