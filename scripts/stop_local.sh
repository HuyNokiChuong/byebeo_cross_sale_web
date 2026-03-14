#!/usr/bin/env bash
set -euo pipefail

PID_FILE="/tmp/personalized-conversion.pid"

if [[ ! -f "${PID_FILE}" ]]; then
  echo "No pid file found (${PID_FILE})."
  exit 0
fi

PID="$(cat "${PID_FILE}")"
if kill -0 "${PID}" 2>/dev/null; then
  kill "${PID}"
  echo "Stopped server pid=${PID}"
else
  echo "Process ${PID} not running"
fi

rm -f "${PID_FILE}"
