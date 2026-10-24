import pika

from .events import ReservationCancelledEvent, ReservationConfirmedEvent


class ReservationEventPublisher:
    def __init__(self, rabbitmq_url: str) -> None:
        self.rabbitmq_url = rabbitmq_url

    def publish(
        self,
        event: ReservationConfirmedEvent | ReservationCancelledEvent,
    ) -> None:
        if isinstance(event, ReservationConfirmedEvent):
            routing_key = "reservation.confirmed"
        elif isinstance(event, ReservationCancelledEvent):
            routing_key = "reservation.cancelled"
        else:
            raise TypeError("event must be a validated reservation lifecycle event")

        body = event.model_dump_json(by_alias=True).encode("utf-8")
        connection = None
        channel = None

        try:
            connection = pika.BlockingConnection(pika.URLParameters(self.rabbitmq_url))

            channel = connection.channel()

            channel.basic_publish(
                exchange="reservation.events",
                routing_key=routing_key,
                body=body,
                properties=pika.BasicProperties(
                    content_type="application/json",
                    delivery_mode=pika.DeliveryMode.Persistent,
                ),
            )
        finally:
            try:
                if channel is not None and channel.is_open:
                    channel.close()
            finally:
                if connection is not None and connection.is_open:
                    connection.close()


def declare_rabbitmq_topology(rabbitmq_url: str) -> None:
    connection = None
    channel = None

    try:
        connection = pika.BlockingConnection(pika.URLParameters(rabbitmq_url))
        channel = connection.channel()

        channel.exchange_declare(
            exchange="reservation.events",
            exchange_type="direct",
            durable=True,
        )
        channel.queue_declare(
            queue="access.events",
            durable=True,
        )
        channel.queue_bind(
            queue="access.events",
            exchange="reservation.events",
            routing_key="reservation.confirmed",
        )
        channel.queue_bind(
            queue="access.events",
            exchange="reservation.events",
            routing_key="reservation.cancelled",
        )
    finally:
        try:
            if channel is not None and channel.is_open:
                channel.close()
        finally:
            if connection is not None and connection.is_open:
                connection.close()
