#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(
    cd "$(dirname "${BASH_SOURCE[0]}")/../.."
    pwd
)"

if [[ ! -f "$ROOT_DIR/.env" ]]; then
    echo "Missing $ROOT_DIR/.env" >&2
    echo "Add the D2 values from .env.example before running this command." >&2
    exit 1
fi

exec docker compose \
    --env-file "$ROOT_DIR/.env" \
    --file "$ROOT_DIR/infrastructure/compose.yaml" \
    --file "$ROOT_DIR/infrastructure/compose.d2-support.yaml" \
    "$@"
