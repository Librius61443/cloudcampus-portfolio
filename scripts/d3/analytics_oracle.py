#!/usr/bin/env python3
"""Compute the expected Deliverable 3 analytics result from local NDJSON."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, TextIO

EVENT_PROPERTIES = {
    "eventId",
    "eventType",
    "reservationId",
    "reservationVersion",
    "resourceId",
    "userId",
    "slot",
    "occurredAt",
}
SLOT_PATTERN = re.compile(r"^(?P<date>\d{4}-\d{2}-\d{2})T(?:[01]\d|2[0-3]):00:00Z$")
EVENT_VERSIONS = {
    "ReservationConfirmed": 1,
    "ReservationCancelled": 2,
}


class DatasetError(ValueError):
    """Raised when a supplied dataset violates the fixed event contract."""


def _non_empty_string(event: dict[str, Any], property_name: str, line_number: int) -> str:
    value = event[property_name]
    if not isinstance(value, str) or not value.strip():
        raise DatasetError(f"line {line_number}: {property_name} must be a non-empty string")
    return value


def validate_event(event: Any, line_number: int) -> tuple[str, str, str]:
    if not isinstance(event, dict):
        raise DatasetError(f"line {line_number}: each line must contain one JSON object")
    if set(event) != EVENT_PROPERTIES:
        missing = sorted(EVENT_PROPERTIES - set(event))
        unknown = sorted(set(event) - EVENT_PROPERTIES)
        raise DatasetError(
            f"line {line_number}: incorrect event properties; missing={missing}, unknown={unknown}"
        )

    for property_name in (
        "eventId",
        "reservationId",
        "resourceId",
        "userId",
    ):
        _non_empty_string(event, property_name, line_number)

    event_type = _non_empty_string(event, "eventType", line_number)
    expected_version = EVENT_VERSIONS.get(event_type)
    if expected_version is None:
        raise DatasetError(f"line {line_number}: unsupported eventType {event_type!r}")
    if type(event["reservationVersion"]) is not int:
        raise DatasetError(f"line {line_number}: reservationVersion must be an integer")
    if event["reservationVersion"] != expected_version:
        raise DatasetError(
            f"line {line_number}: {event_type} requires reservationVersion {expected_version}"
        )

    slot = _non_empty_string(event, "slot", line_number)
    slot_match = SLOT_PATTERN.fullmatch(slot)
    if slot_match is None:
        raise DatasetError(f"line {line_number}: slot must be an exact UTC-hour timestamp")

    occurred_at = _non_empty_string(event, "occurredAt", line_number)
    try:
        parsed_occurred_at = datetime.fromisoformat(occurred_at.replace("Z", "+00:00"))
    except ValueError as error:
        raise DatasetError(f"line {line_number}: occurredAt is not ISO 8601") from error
    if parsed_occurred_at.tzinfo is None:
        raise DatasetError(f"line {line_number}: occurredAt must include a UTC offset")

    return event_type, event["resourceId"], slot_match.group("date")


def aggregate(source: TextIO) -> dict[tuple[str, str], tuple[int, int]]:
    counts: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])
    event_ids: set[str] = set()

    for line_number, line in enumerate(source, start=1):
        if not line.strip():
            raise DatasetError(f"line {line_number}: blank lines are not permitted")
        try:
            event = json.loads(line)
        except json.JSONDecodeError as error:
            raise DatasetError(f"line {line_number}: invalid JSON") from error

        event_type, resource_id, slot_date = validate_event(event, line_number)
        event_id = event["eventId"]
        if event_id in event_ids:
            raise DatasetError(f"line {line_number}: duplicate eventId {event_id!r}")
        event_ids.add(event_id)

        deltas = counts[(resource_id, slot_date)]
        if event_type == "ReservationConfirmed":
            deltas[0] += 1
        else:
            deltas[1] += 1

    result: dict[tuple[str, str], tuple[int, int]] = {}
    for key, (confirmed, cancelled) in counts.items():
        if confirmed <= 0 or cancelled > confirmed:
            raise DatasetError(f"invalid lifecycle totals for {key}: {confirmed}, {cancelled}")
        result[key] = (confirmed, cancelled)
    return result


def write_result(counts: dict[tuple[str, str], tuple[int, int]], output: TextIO) -> None:
    for (resource_id, slot_date), (confirmed, cancelled) in sorted(counts.items()):
        retained = confirmed - cancelled
        cancellation_rate = cancelled / confirmed
        output.write(
            f"{resource_id}\t{slot_date}\t{confirmed}\t{cancelled}\t"
            f"{retained}\t{cancellation_rate:.6f}\n"
        )


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="local NDJSON input file")
    parser.add_argument("--output", type=Path, help="write TSV here instead of standard output")
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()
    try:
        with arguments.input.open(encoding="utf-8") as source:
            counts = aggregate(source)

        if arguments.output is None:
            write_result(counts, sys.stdout)
        else:
            arguments.output.parent.mkdir(parents=True, exist_ok=True)
            with arguments.output.open("w", encoding="utf-8", newline="\n") as output:
                write_result(counts, output)
        return 0
    except (DatasetError, OSError) as error:
        print(f"Oracle failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
