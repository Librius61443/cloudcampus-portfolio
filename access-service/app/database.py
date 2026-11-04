"""Access MongoDB connection lifecycle.

TODO(deliverable-2): Receive validated settings, create the PyMongo client,
select only the configured ``access_db``, and confirm connectivity during
process startup. Return objects that allow each Access runtime process to
provide the authorized database to its repository and close its own client
during shutdown.

Do not define Access collection operations, create application indexes, read
Resource or Reservation databases, or make HTTP and RabbitMQ decisions here.
Those responsibilities belong to the repository and the relevant runtime
composition root.
"""

from pymongo import MongoClient
from pymongo.database import Database

from .config import ServiceSettings, WorkerSettings


class AccessDatabase:
    def __init__(self, client: MongoClient, database: Database):
        self.client = client
        self.database = database

    @classmethod
    def connect(cls, settings: ServiceSettings | WorkerSettings):
        client = MongoClient(settings.mongodb_uri, tz_aware=True)

        try:
            client.admin.command("ping")
            database = client[settings.mongodb_database]
            return cls(client, database)

        except Exception:
            client.close()
            raise

    def close(self) -> None:
        self.client.close()
