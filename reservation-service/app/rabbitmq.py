import pika

def declare_rabitmq_topology(rabbitmq_url: str):
    connection = None
    channel = None

    try:
        connection = pika.BlockingConnection(
            pika.ConnectionParameters(rabbitmq_url)
        )

        channel = connection.channel()

        # Create an exchange
        channel.exchange_declare(
            exchange="reservation.events",
            exchange_type="direct",
            durable=True
        )

        # Create a queue
        channel.queue_declare(
            queue="access.events",
            durable=True
        )

        # Connect exchange to queue
        channel.queue_bind(
            exchange="reservation.events",
            queue="access.events",
            routing_key="reservation.confirmed"
        )

        # Connect exchange to queue
        channel.queue_bind(
            exchange="reservation.events",
            queue="access.events",
            routing_key="reservation.cancelled"
            )

    finally:
        if channel is not None and channel.is_open:
            channel.close()

        if connection is not None and connection.is_open:
            connection.close()
