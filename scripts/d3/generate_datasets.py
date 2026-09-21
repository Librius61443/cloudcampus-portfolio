#!/usr/bin/env python3
"""Generate the fixed Deliverable 3 lifecycle-event datasets."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

SEED = 3111
LARGE_CONFIRMATION_COUNT = 60_000
LARGE_CANCELLATION_COUNT = 40_000
RESOURCE_COUNT = 250
FIRST_SLOT_DATE = date(2035, 1, 1)
SLOT_DATE_COUNT = 90

ROOT_DIR = Path(__file__).resolve().parents[2]
DATASET_DIR = ROOT_DIR / "datasets" / "d3"
DEFAULT_PATHS = {
    "small": DATASET_DIR / "small.ndjson",
    "large": DATASET_DIR / "large.ndjson",
}

EXPECTED_SHA256 = {
    "small": "5c1f1e957fd6c52fbe8cc2df6a9cdf946da33ee6c25a326cac2ad8532322709a",
    "large": "7c368b38505a34b14f8ed1e8ccbb1134b88478be81daaba4843622a7d3eefae8",
}


def _event(
    *,
    event_id: str,
    event_type: str,
    reservation_id: str,
    reservation_version: int,
    resource_id: str,
    user_id: str,
    slot: str,
    occurred_at: str,
) -> dict[str, Any]:
    return {
        "eventId": event_id,
        "eventType": event_type,
        "reservationId": reservation_id,
        "reservationVersion": reservation_version,
        "resourceId": resource_id,
        "userId": user_id,
        "slot": slot,
        "occurredAt": occurred_at,
    }


def small_events() -> Iterable[dict[str, Any]]:
    reservations = [
        ("001", "lab-101", "user-alice", "2035-01-14T09:00:00Z"),
        ("002", "lab-101", "user-bob", "2035-01-14T10:00:00Z"),
        ("003", "room-204", "user-carol", "2035-01-14T09:00:00Z"),
        ("004", "room-204", "user-dan", "2035-01-14T10:00:00Z"),
        ("005", "room-204", "user-erin", "2035-01-14T11:00:00Z"),
        ("006", "room-204", "user-frank", "2035-01-15T09:00:00Z"),
    ]

    for index, (suffix, resource_id, user_id, slot) in enumerate(reservations):
        yield _event(
            event_id=f"evt-small-confirmed-{suffix}",
            event_type="ReservationConfirmed",
            reservation_id=f"res-small-{suffix}",
            reservation_version=1,
            resource_id=resource_id,
            user_id=user_id,
            slot=slot,
            occurred_at=f"2034-12-01T12:{index:02d}:00Z",
        )

    for index, suffix in enumerate(("001", "004", "006")):
        _, resource_id, user_id, slot = next(item for item in reservations if item[0] == suffix)
        yield _event(
            event_id=f"evt-small-cancelled-{suffix}",
            event_type="ReservationCancelled",
            reservation_id=f"res-small-{suffix}",
            reservation_version=2,
            resource_id=resource_id,
            user_id=user_id,
            slot=slot,
            occurred_at=f"2034-12-02T12:{index:02d}:00Z",
        )


def _utc_text(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def large_events() -> Iterable[dict[str, Any]]:
    rng = random.Random(SEED)
    resources = [f"resource-{index:03d}" for index in range(RESOURCE_COUNT)]
    slot_dates = [FIRST_SLOT_DATE + timedelta(days=index) for index in range(SLOT_DATE_COUNT)]
    rng.shuffle(resources)
    rng.shuffle(slot_dates)

    reservations: list[tuple[str, str, str, str]] = []
    confirmation_start = datetime(2034, 10, 1, tzinfo=UTC)

    for index in range(LARGE_CONFIRMATION_COUNT):
        reservation_id = f"res-large-{index:06d}"
        resource_id = resources[index % RESOURCE_COUNT]
        slot_date = slot_dates[(index // RESOURCE_COUNT) % SLOT_DATE_COUNT]
        slot_hour = rng.randrange(24)
        slot = f"{slot_date.isoformat()}T{slot_hour:02d}:00:00Z"
        user_id = f"user-{rng.randrange(2_000):04d}"
        reservations.append((reservation_id, resource_id, user_id, slot))

        yield _event(
            event_id=f"evt-large-confirmed-{index:06d}",
            event_type="ReservationConfirmed",
            reservation_id=reservation_id,
            reservation_version=1,
            resource_id=resource_id,
            user_id=user_id,
            slot=slot,
            occurred_at=_utc_text(confirmation_start + timedelta(seconds=index)),
        )

    cancelled_indexes = sorted(
        rng.sample(range(LARGE_CONFIRMATION_COUNT), LARGE_CANCELLATION_COUNT)
    )
    cancellation_start = datetime(2034, 12, 1, tzinfo=UTC)

    for cancellation_number, reservation_index in enumerate(cancelled_indexes):
        reservation_id, resource_id, user_id, slot = reservations[reservation_index]
        yield _event(
            event_id=f"evt-large-cancelled-{reservation_index:06d}",
            event_type="ReservationCancelled",
            reservation_id=reservation_id,
            reservation_version=2,
            resource_id=resource_id,
            user_id=user_id,
            slot=slot,
            occurred_at=_utc_text(cancellation_start + timedelta(seconds=cancellation_number)),
        )


def dataset_events(name: str) -> Iterable[dict[str, Any]]:
    if name == "small":
        return small_events()
    if name == "large":
        return large_events()
    raise ValueError(f"Unsupported dataset: {name}")


def expected_event_count(name: str) -> int:
    if name == "small":
        return 9
    if name == "large":
        return LARGE_CONFIRMATION_COUNT + LARGE_CANCELLATION_COUNT
    raise ValueError(f"Unsupported dataset: {name}")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_checksum(name: str, path: Path) -> str:
    actual = file_sha256(path)
    expected = EXPECTED_SHA256[name]
    if actual != expected:
        raise ValueError(
            f"{path} has SHA-256 {actual}; expected {expected}. "
            "Regenerate it with the course-supported Python version."
        )
    return actual


def write_dataset(name: str, output_path: Path) -> tuple[int, str]:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = output_path.with_suffix(output_path.suffix + ".tmp")
    count = 0

    with temporary_path.open("w", encoding="utf-8", newline="\n") as output:
        for event in dataset_events(name):
            output.write(json.dumps(event, ensure_ascii=True, separators=(",", ":")))
            output.write("\n")
            count += 1

    if count != expected_event_count(name):
        temporary_path.unlink(missing_ok=True)
        raise RuntimeError(f"Generated {count} events; expected {expected_event_count(name)}")

    try:
        checksum = verify_checksum(name, temporary_path)
    except ValueError:
        temporary_path.unlink(missing_ok=True)
        raise

    temporary_path.replace(output_path)
    return count, checksum


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", choices=("small", "large"))
    output_mode = parser.add_mutually_exclusive_group()
    output_mode.add_argument(
        "--output", type=Path, help="output path (uses the fixed path by default)"
    )
    output_mode.add_argument(
        "--verify",
        type=Path,
        metavar="PATH",
        help="verify an existing file instead of generating it",
    )
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()

    try:
        if arguments.verify is not None:
            checksum = verify_checksum(arguments.dataset, arguments.verify)
            print(f"Verified {arguments.dataset} dataset: {arguments.verify}")
            print(f"SHA-256: {checksum}")
            return 0

        output_path = arguments.output or DEFAULT_PATHS[arguments.dataset]
        count, checksum = write_dataset(arguments.dataset, output_path)
        print(f"Generated {arguments.dataset} dataset: {output_path}")
        print(f"Events: {count}")
        print(f"SHA-256: {checksum}")
        return 0
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Dataset operation failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
