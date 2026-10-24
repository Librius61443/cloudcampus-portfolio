"""RabbitMQ worker runner; the caller owns and supplies the Access processor."""

from .config import load_worker_settings
from .rabbitmq_consumer import AccessWorker, EventProcessor


def run_worker(event_processor: EventProcessor) -> None:
    settings = load_worker_settings()
    worker = AccessWorker(
        rabbitmq_url=settings.rabbitmq_url,
        event_processor=event_processor,
    )
    worker.run()


if __name__ == "__main__":
    raise RuntimeError("Compose the Section 17 Access event processor before starting the worker")
