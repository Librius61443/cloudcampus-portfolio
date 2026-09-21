"""Shared connection helpers for the unrelated Widget messaging example."""

from collections.abc import Callable

import pika
from pika.adapters.blocking_connection import BlockingChannel

ConnectionFactory = Callable[
    [pika.ConnectionParameters],
    pika.BlockingConnection,
]


def close_resources(
    channel: BlockingChannel | None,
    connection: pika.BlockingConnection | None,
) -> None:
    """Close the channel before its owning connection."""

    try:
        if channel is not None and channel.is_open:
            channel.close()
    finally:
        if connection is not None and connection.is_open:
            connection.close()
