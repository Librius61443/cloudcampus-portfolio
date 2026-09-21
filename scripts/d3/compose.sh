#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(
    cd "$(dirname "${BASH_SOURCE[0]}")/../.."
    pwd
)"

if [[ ! -f "$ROOT_DIR/.env" ]]; then
    echo "Missing $ROOT_DIR/.env. Copy .env.example and set local secrets." >&2
    exit 2
fi

exec docker compose \
    --env-file "$ROOT_DIR/.env" \
    --file "$ROOT_DIR/infrastructure/compose.yaml" \
    --file "$ROOT_DIR/infrastructure/compose.d2-support.yaml" \
    --file "$ROOT_DIR/infrastructure/compose.d3-hadoop.yaml" \
    --file "$ROOT_DIR/infrastructure/compose.d3-security.yaml" \
    "$@"
