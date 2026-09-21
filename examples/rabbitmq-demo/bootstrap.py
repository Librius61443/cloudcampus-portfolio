"""Declare Widget topology through a temporary startup connection."""

import os

import pika
from connection import ConnectionFactory, close_resources
from pika.adapters.blocking_connection import BlockingChannel
from topology import declare_topology


def declare_topology_at_startup(
    rabbitmq_url: str,
    *,
    connection_factory: ConnectionFactory = pika.BlockingConnection,
) -> None:
    """Open, declare, and close without retaining a RabbitMQ connection."""

    connection: pika.BlockingConnection | None = None
    channel: BlockingChannel | None = None

    try:
        connection = connection_factory(pika.URLParameters(rabbitmq_url))
        channel = connection.channel()
        declare_topology(channel)
    finally:
        close_resources(channel, connection)


def main() -> None:
    """Declare the example topology and exit."""

    declare_topology_at_startup(os.environ["RABBITMQ_URL"])
    print("Declared Widget RabbitMQ topology")


if __name__ == "__main__":
    main()
