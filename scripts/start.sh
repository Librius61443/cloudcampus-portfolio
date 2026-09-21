#!/usr/bin/env bash

set -euo pipefail

# Start the complete Compose application after both D1 service entries are complete.
# During early local development, start MongoDB explicitly with the command
# documented in README.md instead of using this whole-system helper.

ROOT_DIR="$(
    cd "$(dirname "${BASH_SOURCE[0]}")/.."
    pwd
)"

if [[ ! -f "$ROOT_DIR/.env" ]]; then
    echo "Missing $ROOT_DIR/.env" >&2
    echo "Create it from .env.example before starting the environment." >&2
    exit 1
fi

echo "Building and starting the CloudCampus environment..."

docker compose \
    --env-file "$ROOT_DIR/.env" \
    --file "$ROOT_DIR/infrastructure/compose.yaml" \
    up --build --detach --wait --wait-timeout 120

echo "CloudCampus services are running and healthy."

docker compose \
    --env-file "$ROOT_DIR/.env" \
    --file "$ROOT_DIR/infrastructure/compose.yaml" \
    ps
