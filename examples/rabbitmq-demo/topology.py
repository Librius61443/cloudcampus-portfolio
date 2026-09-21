"""RabbitMQ topology for the unrelated Widget messaging example."""

from pika.adapters.blocking_connection import BlockingChannel

EXCHANGE_NAME = "widget.events"
QUEUE_NAME = "widget.audit"
ROUTING_KEYS = (
    "widget.stocked",
    "widget.depleted",
)


def declare_topology(channel: BlockingChannel) -> None:
    """Declare the durable Widget exchange, queue, and bindings."""

    channel.exchange_declare(
        exchange=EXCHANGE_NAME,
        exchange_type="direct",
        durable=True,
    )
    channel.queue_declare(
        queue=QUEUE_NAME,
        durable=True,
    )

    for routing_key in ROUTING_KEYS:
        channel.queue_bind(
            queue=QUEUE_NAME,
            exchange=EXCHANGE_NAME,
            routing_key=routing_key,
        )
