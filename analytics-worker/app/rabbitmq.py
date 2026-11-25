def declare_analytics_topology(channel):

    channel.exchange_declare(
        exchange="reservation.events",
        exchange_type="direct",
        durable=True
    )

    channel.queue_declare(
        queue="analytics.events",
        durable=True
    )

    channel.queue_bind(
        exchange="reservation.events",
        queue="analytics.events",
        routing_key="reservation.confirmed"
    )

    channel.queue_bind(
        exchange="reservation.events",
        queue="analytics.events",
        routing_key="reservation.cancelled"
    )
