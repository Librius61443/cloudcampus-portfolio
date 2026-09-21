#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(
    cd "$(dirname "${BASH_SOURCE[0]}")/.."
    pwd
)"

PYTHON_BIN="${PYTHON_BIN:-$ROOT_DIR/.venv/bin/python}"

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
    echo "Python interpreter not found: $PYTHON_BIN" >&2
    echo "Create .venv or set PYTHON_BIN to another interpreter." >&2
    exit 1
fi

echo "Running Resource Service health test"
(
    cd "$ROOT_DIR/resource-service"
    "$PYTHON_BIN" -m pytest tests/test_health.py
)

echo "Running Reservation Service health test"
(
    cd "$ROOT_DIR/reservation-service"
    "$PYTHON_BIN" -m pytest tests/test_health.py
)

echo "Running Access Service health test"
(
    cd "$ROOT_DIR/access-service"
    "$PYTHON_BIN" -m pytest tests/test_health.py
)
