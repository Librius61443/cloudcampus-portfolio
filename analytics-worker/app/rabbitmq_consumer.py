from typing import Protocol

import pika
from pika.adapters.blocking_connection import BlockingChannel
from pika.spec import Basic, BasicProperties

from .events import ReservationLifecycleEvent, decode_event
from .hdfs_store import HDFSStorageResult
from .rabbitmq import declare_analytics_topology


class EventProcessor(Protocol):
    def process(self, event: ReservationLifecycleEvent) -> HDFSStorageResult: ...


class AnalyticsWorker:
    def __init__(self, rabbitmq_url: str, processor: EventProcessor) -> None:
        self.rabbitmq_url = rabbitmq_url
        self.processor = processor

    def handle_message(
        self,
        channel: BlockingChannel,
        method: Basic.Deliver,
        properties: BasicProperties,
        body: bytes,
    ) -> None:
        del properties
        event = decode_event(body)
        result = self.processor.process(event)

        if result not in {
            HDFSStorageResult.STORED,
            HDFSStorageResult.ALREADY_STORED,
        }:
            raise RuntimeError("Unexpected storage result")

        channel.basic_ack(delivery_tag=method.delivery_tag)

    def run(self) -> None:
        connection = None
        channel = None

        try:
            connection = pika.BlockingConnection(pika.URLParameters(self.rabbitmq_url))
            channel = connection.channel()
            declare_analytics_topology(channel)
            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(
                queue="analytics.events",
                on_message_callback=self.handle_message,
                auto_ack=False,
            )
            channel.start_consuming()
        finally:
            if channel is not None and channel.is_open:
                channel.close()
            if connection is not None and connection.is_open:
                connection.close()
