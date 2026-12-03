from .config import load_settings
from .event_processor import AnalyticsEventProcessor
from .hdfs_store import HDFSEventStore
from .rabbitmq_consumer import AnalyticsWorker


def main() -> None:
    settings = load_settings()

    hdfs_store = HDFSEventStore(
        webhdfs_url=settings.hdfs_web_url,
        timeout_seconds=settings.hdfs_timeout_seconds,
    )

    processor = AnalyticsEventProcessor(hdfs_store)

    worker = AnalyticsWorker(
        rabbitmq_url=settings.rabbitmq_url,
        processor=processor,
    )

    worker.run()


if __name__ == "__main__":
    main()
