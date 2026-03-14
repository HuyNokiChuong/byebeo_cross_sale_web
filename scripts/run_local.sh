#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PORT="${PORT:-8000}"
HOST="${HOST:-127.0.0.1}"
PID_FILE="/tmp/personalized-conversion.pid"
LOG_FILE="/tmp/personalized-conversion.log"

if curl -fsS "http://${HOST}:${PORT}/health" >/dev/null 2>&1; then
  echo "Server already reachable at http://${HOST}:${PORT}"
  exit 0
fi

if [[ -f "${PID_FILE}" ]]; then
  PID="$(cat "${PID_FILE}")"
  if kill -0 "${PID}" 2>/dev/null; then
    echo "Server already running: pid=${PID}, url=http://${HOST}:${PORT}"
    exit 0
  fi
fi

cd "${ROOT_DIR}"
nohup python3 -m uvicorn app.main:app --host "${HOST}" --port "${PORT}" > "${LOG_FILE}" 2>&1 &
PID=$!
echo "${PID}" > "${PID_FILE}"

sleep 1
if ! curl -fsS "http://${HOST}:${PORT}/health" >/dev/null 2>&1; then
  echo "Failed to start server. Check log: ${LOG_FILE}"
  exit 1
fi

echo "Started server pid=${PID}"
echo "Log: ${LOG_FILE}"
echo "Health: http://${HOST}:${PORT}/health"
