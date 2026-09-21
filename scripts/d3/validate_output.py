#!/usr/bin/env python3
"""Validate Hadoop output against the independent Deliverable 3 oracle."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import TextIO

from analytics_oracle import DatasetError, aggregate
from generate_datasets import DEFAULT_PATHS, verify_checksum

RATE_PATTERN = re.compile(r"^(?:0|1)\.\d{6}$")
AnalyticsKey = tuple[str, str]
AnalyticsResult = tuple[int, int, int, str]


class OutputError(ValueError):
    """Raised when Hadoop output violates the fixed result contract."""


def parse_output(source: TextIO) -> dict[AnalyticsKey, AnalyticsResult]:
    """Parse complete six-column Hadoop output without assuming line order."""

    results: dict[AnalyticsKey, AnalyticsResult] = {}
    for line_number, line in enumerate(source, start=1):
        fields = line.rstrip("\n").split("\t")
        if len(fields) != 6:
            raise OutputError(f"line {line_number}: expected six tab-separated result fields")

        resource_id, slot_date = fields[0], fields[1]
        if not resource_id or not slot_date:
            raise OutputError(f"line {line_number}: result key fields must not be empty")
        key = (resource_id, slot_date)
        if key in results:
            raise OutputError(f"line {line_number}: duplicate result key {key}")

        try:
            confirmed, cancelled, retained = (int(value) for value in fields[2:5])
        except ValueError as error:
            raise OutputError(f"line {line_number}: counts must be integers") from error
        rate = fields[5]
        if confirmed <= 0 or cancelled < 0 or cancelled > confirmed:
            raise OutputError(f"line {line_number}: invalid confirmation/cancellation counts")
        if retained != confirmed - cancelled:
            raise OutputError(f"line {line_number}: retainedCount is inconsistent")
        if RATE_PATTERN.fullmatch(rate) is None:
            raise OutputError(f"line {line_number}: cancellationRate must have six decimal places")
        if rate != f"{cancelled / confirmed:.6f}":
            raise OutputError(f"line {line_number}: cancellationRate is inconsistent")

        results[key] = (confirmed, cancelled, retained, rate)

    if not results:
        raise OutputError("analytics output is empty")
    return results


def expected_output(dataset_path: Path) -> dict[AnalyticsKey, AnalyticsResult]:
    """Compute expected records through the independent event-history oracle."""

    with dataset_path.open(encoding="utf-8") as source:
        counts = aggregate(source)

    return {
        key: (
            confirmed,
            cancelled,
            confirmed - cancelled,
            f"{cancelled / confirmed:.6f}",
        )
        for key, (confirmed, cancelled) in counts.items()
    }


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", choices=("small", "large"))
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()
    dataset_path = DEFAULT_PATHS[arguments.dataset]

    try:
        verify_checksum(arguments.dataset, dataset_path)
        actual = parse_output(sys.stdin)
        expected = expected_output(dataset_path)
        if actual != expected:
            missing = sorted(expected.keys() - actual.keys())
            unexpected = sorted(actual.keys() - expected.keys())
            changed = sorted(
                key for key in actual.keys() & expected.keys() if actual[key] != expected[key]
            )
            raise OutputError(
                "analytics output does not match the oracle; "
                f"missing={missing[:3]}, unexpected={unexpected[:3]}, changed={changed[:3]}"
            )
    except (DatasetError, OutputError, OSError, ValueError) as error:
        print(f"Validation failed: {error}", file=sys.stderr)
        return 1

    print(f"Validation passed: {arguments.dataset} dataset, {len(actual)} result groups")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
