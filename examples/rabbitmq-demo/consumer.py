"""Consume Widget events with prefetch one and manual acknowledgement."""

import json
import os
from typing import Any

import pika
from connection import ConnectionFactory, close_resources
from pika.adapters.blocking_connection import BlockingChannel
from topology import QUEUE_NAME, declare_topology


def handle_delivery(
    channel: BlockingChannel,
    method: Any,
    properties: pika.BasicProperties,
    body: bytes,
) -> None:
    """Decode one JSON message and ACK only after processing succeeds."""

    del properties
    event = json.loads(body.decode("utf-8"))
    print(json.dumps(event, indent=2, sort_keys=True))
    channel.basic_ack(delivery_tag=method.delivery_tag)


def consume(
    rabbitmq_url: str,
    *,
    connection_factory: ConnectionFactory = pika.BlockingConnection,
) -> None:
    """Consume Widget events using one long-lived connection."""

    connection: pika.BlockingConnection | None = None
    channel: BlockingChannel | None = None

    try:
        connection = connection_factory(pika.URLParameters(rabbitmq_url))
        channel = connection.channel()
        declare_topology(channel)
        channel.basic_qos(prefetch_count=1)
        channel.basic_consume(
            queue=QUEUE_NAME,
            on_message_callback=handle_delivery,
            auto_ack=False,
        )
        channel.start_consuming()
    finally:
        close_resources(channel, connection)


def main() -> None:
    """Run the Widget consumer until it is interrupted."""

    consume(os.environ["RABBITMQ_URL"])


if __name__ == "__main__":
    main()
