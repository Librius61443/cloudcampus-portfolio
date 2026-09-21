#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(
    cd "$(dirname "${BASH_SOURCE[0]}")/../.."
    pwd
)"

if [[ $# -eq 0 ]]; then
    cat >&2 <<'EOF'
Run an HDFS command inside the course NameNode container.

Usage:
  ./scripts/d3/hdfs.sh COMMAND [ARGUMENT ...]

Examples:
  ./scripts/d3/hdfs.sh dfs -ls /
  ./scripts/d3/hdfs.sh dfs -mkdir -p /cloudcampus/events/reservations/live
EOF
    exit 2
fi

exec "$ROOT_DIR/scripts/d3/compose.sh" exec -T namenode hdfs "$@"
