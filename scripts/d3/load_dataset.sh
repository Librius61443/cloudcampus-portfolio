#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(
    cd "$(dirname "${BASH_SOURCE[0]}")/../.."
    pwd
)"

PYTHON_BIN="${PYTHON_BIN:-$ROOT_DIR/.venv/bin/python}"
if [[ ! -x "$PYTHON_BIN" ]]; then
    PYTHON_BIN="$(command -v python3 || true)"
fi
if [[ -z "$PYTHON_BIN" ]]; then
    echo "Python 3 is required to prepare Deliverable 3 datasets." >&2
    exit 2
fi

case "${1:-}" in
    small|large)
        DATASET="$1"
        ;;
    -h|--help|help|"")
        cat <<'EOF'
Load one deterministic Deliverable 3 dataset into its fixed HDFS input root.

Usage:
  ./scripts/d3/load_dataset.sh small
  ./scripts/d3/load_dataset.sh large

The selected HDFS input directory is replaced. Other HDFS dataset and output
directories are not changed.
EOF
        if [[ -z "${1:-}" ]]; then
            exit 2
        fi
        exit 0
        ;;
    *)
        echo "Unknown dataset: $1 (expected small or large)" >&2
        exit 2
        ;;
esac

LOCAL_PATH="$ROOT_DIR/datasets/d3/$DATASET.ndjson"
HDFS_ROOT="/cloudcampus/datasets/d3-$DATASET"
HDFS_FILE="$HDFS_ROOT/events.ndjson"

if [[ "$DATASET" == "large" && ! -f "$LOCAL_PATH" ]]; then
    "$PYTHON_BIN" "$ROOT_DIR/scripts/d3/generate_datasets.py" large
fi

"$PYTHON_BIN" "$ROOT_DIR/scripts/d3/generate_datasets.py" \
    "$DATASET" --verify "$LOCAL_PATH"

"$ROOT_DIR/scripts/d3/compose.sh" exec -T namenode \
    hdfs dfs -rm -r -f "$HDFS_ROOT"
"$ROOT_DIR/scripts/d3/compose.sh" exec -T namenode \
    hdfs dfs -mkdir -p "$HDFS_ROOT"
"$ROOT_DIR/scripts/d3/compose.sh" exec -T namenode \
    hdfs dfs -put - "$HDFS_FILE" < "$LOCAL_PATH"
"$ROOT_DIR/scripts/d3/compose.sh" exec -T namenode \
    hdfs dfs -test -e "$HDFS_FILE"

LINE_COUNT="$(
    "$ROOT_DIR/scripts/d3/compose.sh" exec -T namenode \
        hdfs dfs -cat "$HDFS_FILE" | wc -l
)"

echo "Loaded $DATASET dataset into $HDFS_FILE"
echo "HDFS records: $LINE_COUNT"
