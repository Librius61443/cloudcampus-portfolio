"""RabbitMQ delivery mechanics for the Access Worker."""

from typing import Protocol

import pika
from pika.adapters.blocking_connection import BlockingChannel
from pika.spec import Basic, BasicProperties

from .events import ReservationLifecycleEvent, decode_reservation_event


class EventProcessor(Protocol):
    def process(self, event: ReservationLifecycleEvent) -> None: ...


class AccessWorker:
    def __init__(self, rabbitmq_url: str, event_processor: EventProcessor) -> None:
        self.rabbitmq_url = rabbitmq_url
        self.event_processor = event_processor

    def handle_message(
        self,
        channel: BlockingChannel,
        method: Basic.Deliver,
        properties: BasicProperties,
        body: bytes,
    ) -> None:
        del properties
        event = decode_reservation_event(body)
        self.event_processor.process(event)

        channel.basic_ack(delivery_tag=method.delivery_tag)

    def run(self) -> None:
        connection = None
        channel = None

        try:
            connection = pika.BlockingConnection(pika.URLParameters(self.rabbitmq_url))
            channel = connection.channel()
            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(
                queue="access.events",
                on_message_callback=self.handle_message,
                auto_ack=False,
            )
            channel.start_consuming()
        finally:
            if channel is not None and channel.is_open:
                channel.close()
            if connection is not None and connection.is_open:
                connection.close()
