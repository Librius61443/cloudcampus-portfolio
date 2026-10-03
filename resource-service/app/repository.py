"""Resource Service persistence and query operations."""

from typing import Any

from pymongo import ASCENDING, ReturnDocument
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from .models import Resource, ResourceCreate, ResourceStatus


class ResourceIdConflictError(Exception):
    """Raised when resourceId already exists."""


class ResourceRepository:
    def __init__(self, database: Database) -> None:
        self._collection = database["resources"]

    def create_indexes(self) -> None:
        # Required unique application index.
        self._collection.create_index(
            [("resourceId", ASCENDING)],
            unique=True,
            name="resource_id_unique",
        )

        # Query-driven index.
        self._collection.create_index(
            [
                ("type", ASCENDING),
                ("status", ASCENDING),
            ],
            name="type_status_query",
        )

    def create(self, resource: ResourceCreate) -> Resource:
        document = resource.model_dump(by_alias=True)

        try:
            self._collection.insert_one(document)
        except DuplicateKeyError as exc:
            raise ResourceIdConflictError(resource.resource_id) from exc

        return Resource.model_validate(document)

    def get(self, resource_id: str) -> Resource | None:
        document = self._collection.find_one(
            {"resourceId": resource_id},
            {"_id": 0},
        )

        if document is None:
            return None

        return Resource.model_validate(document)

    def list(
        self,
        *,
        resource_type: str | None = None,
        building: str | None = None,
        status: ResourceStatus | None = None,
        min_capacity: int | None = None,
    ) -> list[Resource]:
        query: dict[str, Any] = {}

        if resource_type is not None:
            query["type"] = resource_type

        if building is not None:
            query["building"] = building

        if status is not None:
            query["status"] = status.value

        if min_capacity is not None:
            query["capacity"] = {
                "$gte": min_capacity,
            }

        cursor = self._collection.find(query, {"_id": 0}).sort("resourceId", ASCENDING)

        return [Resource.model_validate(document) for document in cursor]

    def update(
        self,
        resource_id: str,
        changes: dict[str, Any],
    ) -> Resource | None:
        document = self._collection.find_one_and_update(
            {"resourceId": resource_id},
            {"$set": changes},
            projection={"_id": 0},
            return_document=ReturnDocument.AFTER,
        )

        if document is None:
            return None

        return Resource.model_validate(document)
