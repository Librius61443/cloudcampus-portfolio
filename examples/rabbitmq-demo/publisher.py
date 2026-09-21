"""Publish one persistent JSON message for the Widget example."""

import json
import os
from collections.abc import Mapping

import pika
from connection import ConnectionFactory, close_resources
from pika.adapters.blocking_connection import BlockingChannel
from topology import EXCHANGE_NAME, ROUTING_KEYS


def publish_event(
    rabbitmq_url: str,
    *,
    routing_key: str,
    event: Mapping[str, object],
    connection_factory: ConnectionFactory = pika.BlockingConnection,
) -> None:
    """Publish one Widget event using a connection owned by this call."""

    if routing_key not in ROUTING_KEYS:
        raise ValueError(f"unsupported Widget routing key: {routing_key}")

    body = json.dumps(
        event,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    properties = pika.BasicProperties(
        content_type="application/json",
        delivery_mode=pika.DeliveryMode.Persistent,
    )
    connection: pika.BlockingConnection | None = None
    channel: BlockingChannel | None = None

    try:
        connection = connection_factory(pika.URLParameters(rabbitmq_url))
        channel = connection.channel()
        channel.basic_publish(
            exchange=EXCHANGE_NAME,
            routing_key=routing_key,
            body=body,
            properties=properties,
        )
    finally:
        close_resources(channel, connection)


def main() -> None:
    """Publish a sample WidgetStocked event."""

    rabbitmq_url = os.environ["RABBITMQ_URL"]
    publish_event(
        rabbitmq_url,
        routing_key="widget.stocked",
        event={
            "eventType": "WidgetStocked",
            "quantity": 5,
            "widgetId": "widget-demo-17",
        },
    )
    print("Published WidgetStocked event")


if __name__ == "__main__":
    main()
