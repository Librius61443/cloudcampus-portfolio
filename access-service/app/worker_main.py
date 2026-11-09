"""RabbitMQ worker runner and production composition root."""

from .config import load_worker_settings
from .database import AccessDatabase
from .event_processor import AccessEventProcessor
from .provider_client import AccessProviderClient
from .rabbitmq_consumer import AccessWorker, EventProcessor
from .repository import AccessRepository


def run_worker(event_processor: EventProcessor | None = None) -> None:
    settings = load_worker_settings()
    database = AccessDatabase.connect(settings)
    provider_client = None
    try:
        repository = AccessRepository(database.database)
        repository.create_indexes()
        if event_processor is None:
            provider_client = AccessProviderClient(
                base_url=settings.access_provider_url,
                timeout_seconds=settings.access_provider_timeout_seconds,
            )
            event_processor = AccessEventProcessor(repository, provider_client)

        # Directly from Copilot: compose the real worker at its executable entry point so Compose no longer exits with the starter RuntimeError.
        AccessWorker(
            rabbitmq_url=settings.rabbitmq_url,
            event_processor=event_processor,
        ).run()
    finally:
        if provider_client is not None:
            provider_client.close()
        database.close()


if __name__ == "__main__":
    run_worker()
