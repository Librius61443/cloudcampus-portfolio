#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(
    cd "$(dirname "${BASH_SOURCE[0]}")/../.."
    pwd
)"

usage() {
    cat <<'EOF'
Run, inspect, or validate the fixed Deliverable 3 Hadoop Streaming job.

Usage:
  ./scripts/d3/analytics.sh run small
  ./scripts/d3/analytics.sh run large
  ./scripts/d3/analytics.sh inspect small|large
  ./scripts/d3/analytics.sh validate small|large

Commands:
  run       Verify and load the dataset, replace only its output directory,
            and submit the mapper and reducer through YARN.
  inspect   Print all result records from the dataset's HDFS output.
  validate  Compare the complete HDFS output with the independent oracle.
EOF
}

require_dataset() {
    case "${1:-}" in
        small|large)
            DATASET="$1"
            ;;
        *)
            echo "Dataset must be small or large." >&2
            usage >&2
            exit 2
            ;;
    esac
}

if [[ $# -eq 1 && "${1:-}" =~ ^(-h|--help|help)$ ]]; then
    usage
    exit 0
fi

if [[ $# -ne 2 ]]; then
    usage >&2
    exit 2
fi

COMMAND="$1"
require_dataset "$2"

HDFS_INPUT="/cloudcampus/datasets/d3-$DATASET"
HDFS_OUTPUT="/cloudcampus/output/d3-$DATASET"
STREAMING_JAR="/opt/hadoop/share/hadoop/tools/lib/hadoop-streaming-3.4.2.jar"
MAPPER="/opt/cloudcampus/mapreduce/mapper.py"
REDUCER="/opt/cloudcampus/mapreduce/reducer.py"

inspect_output() {
    "$ROOT_DIR/scripts/d3/compose.sh" exec -T namenode \
        hdfs dfs -cat "$HDFS_OUTPUT/part-*"
}

case "$COMMAND" in
    run)
        "$ROOT_DIR/scripts/d3/load_dataset.sh" "$DATASET"
        "$ROOT_DIR/scripts/d3/compose.sh" exec -T namenode \
            hdfs dfs -rm -r -f "$HDFS_OUTPUT"
        "$ROOT_DIR/scripts/d3/compose.sh" exec -T namenode \
            yarn jar "$STREAMING_JAR" \
            -D "mapreduce.job.name=cloudcampus-d3-$DATASET" \
            -D mapreduce.job.reduces=1 \
            -files "$MAPPER#mapper.py,$REDUCER#reducer.py" \
            -mapper "python3 mapper.py" \
            -reducer "python3 reducer.py" \
            -input "$HDFS_INPUT" \
            -output "$HDFS_OUTPUT"
        ;;
    inspect)
        inspect_output
        ;;
    validate)
        PYTHON_BIN="${PYTHON_BIN:-$ROOT_DIR/.venv/bin/python}"
        if [[ ! -x "$PYTHON_BIN" ]]; then
            PYTHON_BIN="$(command -v python3 || true)"
        fi
        if [[ -z "$PYTHON_BIN" ]]; then
            echo "Python 3 is required to validate analytics output." >&2
            exit 2
        fi
        inspect_output | "$PYTHON_BIN" "$ROOT_DIR/scripts/d3/validate_output.py" "$DATASET"
        ;;
    *)
        echo "Unknown command: $COMMAND" >&2
        usage >&2
        exit 2
        ;;
esac
