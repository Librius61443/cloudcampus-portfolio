from typing import Any

from models import StoredWidget
from pymongo import ASCENDING
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError


class DuplicateWidgetError(Exception):
    """Raised when a widget already exists with the requested SKU."""


class WidgetRepository:
    def __init__(self, database: Database[dict[str, Any]]) -> None:
        self._widgets: Collection[dict[str, Any]] = database.get_collection("widgets")

    def create_indexes(self) -> None:
        self._widgets.create_index(
            [("sku", ASCENDING)],
            name="unique_widget_sku",
            unique=True,
        )

    def add(self, widget: StoredWidget) -> None:
        try:
            self._widgets.insert_one(widget.model_dump())
        except DuplicateKeyError as exc:
            raise DuplicateWidgetError(widget.sku) from exc

    def find_by_sku(self, sku: str) -> StoredWidget | None:
        document = self._widgets.find_one(
            {"sku": sku},
            {"_id": False},
        )

        if document is None:
            return None

        return StoredWidget.model_validate(document)
