#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

./scripts/run_local.sh
sleep 1
python3 scripts/seed_test_data.py --sessions "${SESSIONS:-150}" --seed "${SEED:-42}"
