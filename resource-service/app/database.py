"""Resource Service MongoDB connection lifecycle."""

from pymongo import MongoClient
from pymongo.database import Database

from .config import Settings


class DatabaseConnection:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: MongoClient | None = None
        self._database: Database | None = None

    def connect(self) -> Database:
        self._client = MongoClient(
            self._settings.mongodb_uri,
            serverSelectionTimeoutMS=5000,
        )

        # Force an actual connection attempt now.
        self._client.admin.command("ping")

        self._database = self._client[self._settings.mongodb_database]

        return self._database

    def close(self) -> None:
        if self._client is not None:
            self._client.close()

        self._client = None
        self._database = None
