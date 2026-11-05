"""Access persistence and atomic state-transition boundary.

TODO(deliverable-2): Implement the repository around the Access collection. It
receives an already authorized PyMongo ``Database`` from ``database.py``
and owns repeatable application-index creation, persistence, reconstruction of
validated Access models, and lookup by reservation and owner.

Enforce the one-record-per-``reservationId`` invariant with the required
database uniqueness rule. Store Access datetimes as native MongoDB datetime
values and omit MongoDB's internal ``_id`` from application models.

Section 17 later adds atomic, version-aware state transitions to this same
boundary. Do not read environment files, create unrelated clients, call the
Access Provider, consume RabbitMQ messages, define HTTP routes, or choose HTTP
status codes here.
"""

from typing import Any

from pymongo import ASCENDING, ReturnDocument
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from .models import AccessRecord, AccessStatus

class AccessRepository:
    def __init__(self, database: Database) -> None:
        self.collection = database["access_records"]

    def create_indexes(self) -> None:
        self.collection.create_index(
            [("reservationId", ASCENDING)], unique=True, name="reservation_id_unique"
        )
    
    def get_owned(
        self,
        reservation_id: str,
        user_id: str,
    ) -> StoredReservation | None:
        document = self.collection.find_one(
            {"reservationId": reservation_id, "userId": user_id},
            {"_id": 0},
        )

        if document is None:
            return None

        return AccessRecord.model_validate(document)
