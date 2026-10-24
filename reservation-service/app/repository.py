"""Reservation Service persistence and query operations.

Implement the repository boundary around the ``reservations`` collection. It
receives an authorized ``reservation_db`` from ``database.py`` and implements
repeatable index creation, insertion, owner-restricted retrieval, filtered
owner listing with deterministic ordering, confirmed-slot lookup, and
conditional cancellation.

Create the required unique ``reservationId`` application index and justified
query-driven indexes for the operations in handout Section 11. Store native
UTC-aware datetimes, omit MongoDB ``_id`` from API data, return validated
models, and translate duplicate or state conflicts into repository-level
failures.

Cancellation must conditionally match ``reservationId``, ``userId``, and
``CONFIRMED`` in one atomic update. Do not read ``.env``, call Resource Service,
implement business sequencing, or choose HTTP responses here.

Deliverable 2 extension: strengthen confirmed-slot uniqueness at the MongoDB
boundary, translate an occupied-slot insertion into a repository-level result,
and store ``CANCELLED`` with reservation version 2 in the existing conditional
cancellation update. See handout Sections 6 and 7.
"""

from datetime import UTC, date, datetime, time, timedelta

from pymongo import ASCENDING, ReturnDocument
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from .models import Reservation, ReservationStatus, StoredReservation


class SlotConflictError(Exception):
    """Raised when the slot is already occupied."""


class ReservationIdConflictError(Exception):
    """Raised when reservationId already exists."""


class ReservationRepository:
    def __init__(self, database: Database) -> None:
        self._collection = database["reservations"]

    def create_indexes(self) -> None:
        # Required unique application index.
        self._collection.create_index(
            [("reservationId", ASCENDING)],
            unique=True,
            name="reservation_id_unique",
        )

        # Query-driven index.
        self._collection.create_index(
            [
                ("resourceId", ASCENDING),
                ("slot", ASCENDING),
                ("status", ASCENDING),
            ],
            name="slot_occupied_unique",
        )

        self._collection.create_index(
            [
                ("resourceId", ASCENDING),
                ("slot", ASCENDING),
            ],
            unique=True,
            partialFilterExpression={
                "status": ReservationStatus.CONFIRMED.value,
            },
            name="confirmed_resource_slot_unique",
        )

    def create(self, reservation: Reservation) -> StoredReservation:
        return self.create_confirmed(reservation)

    def create_confirmed(self, reservation: Reservation) -> StoredReservation:
        stored = StoredReservation(
            **reservation.model_dump(by_alias=True),
            reservationVersion=1,
        )
        document = stored.model_dump(by_alias=True, exclude={"slot", "created_at"})
        document["slot"] = reservation.slot
        document["createdAt"] = reservation.created_at
        document["status"] = reservation.status.value

        try:
            self._collection.insert_one(document)
        except DuplicateKeyError as exc:
            key_pattern = (exc.details or {}).get("keyPattern", {})
            if set(key_pattern) == {"resourceId", "slot"}:
                raise SlotConflictError(reservation.reservation_id) from exc
            if set(key_pattern) == {"reservationId"}:
                raise ReservationIdConflictError(reservation.reservation_id) from exc
            raise

        return stored

    def get_owned(
        self,
        reservation_id: str,
        user_id: str,
    ) -> StoredReservation | None:
        document = self._collection.find_one(
            {"reservationId": reservation_id, "userId": user_id},
            {"_id": 0},
        )

        if document is None:
            return None

        return StoredReservation.model_validate(document)

    def list_owned(
        self,
        *,
        user_id: str,
        status: ReservationStatus | None = None,
        date_filter: date | None = None,
    ) -> list[StoredReservation]:
        query = {
            "userId": user_id,
        }

        if status is not None:
            query["status"] = status.value

        if date_filter is not None:
            start = datetime.combine(
                date_filter,
                time.min,
                tzinfo=UTC,
            )

            end = start + timedelta(days=1)

            query["slot"] = {
                "$gte": start,
                "$lt": end,
            }

        cursor = self._collection.find(query, {"_id": 0}).sort(
            [
                ("createdAt", ASCENDING),
                ("reservationId", ASCENDING),
            ]
        )

        return [StoredReservation.model_validate(document) for document in cursor]

    def is_slot_occupied(self, *, resource_id: str, slot: datetime) -> bool:
        return (
            self._collection.count_documents(
                {
                    "resourceId": resource_id,
                    "slot": slot,
                    "status": ReservationStatus.CONFIRMED.value,
                },
                limit=1,
            )
            > 0
        )

    def cancel_confirmed(
        self,
        *,
        reservation_id: str,
        user_id: str,
    ) -> StoredReservation | None:
        document = self._collection.find_one_and_update(
            {
                "reservationId": reservation_id,
                "userId": user_id,
                "status": ReservationStatus.CONFIRMED.value,
            },
            {
                "$set": {
                    "status": ReservationStatus.CANCELLED.value,
                    "reservationVersion": 2,
                }
            },
            projection={"_id": 0},
            return_document=ReturnDocument.AFTER,
        )

        if document is None:
            return None

        return StoredReservation.model_validate(document)
