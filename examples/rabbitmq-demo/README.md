# Unrelated RabbitMQ Example

This example demonstrates Pika mechanics using Widget inventory events. It is
not CloudCampus application code and must not be imported by a CloudCampus
service.

The files have separate responsibilities:

- `topology.py` declares a durable direct exchange, queue, and two bindings.
- `bootstrap.py` opens a temporary connection, declares that topology, and exits.
- `publisher.py` opens one connection, publishes one persistent JSON message,
  and closes its resources.
- `consumer.py` owns a long-lived connection, uses prefetch 1, and manually
  acknowledges a delivery only after its JSON processing succeeds.
- `connection.py` demonstrates channel-before-connection cleanup.

The names `widget.events`, `widget.audit`, `widget.stocked`, and
`widget.depleted` belong only to this example. Use the fixed CloudCampus names
from the Deliverable 2 handout in your application.

## Run against the supplied RabbitMQ server

Start RabbitMQ from the repository root:

```bash
./scripts/d2/compose.sh up --detach --wait rabbitmq
```

Create `reservation-service/.env` from its template and replace the RabbitMQ
password with the value used in the repository-root `.env`. Load the
host-facing URL:

```bash
set -a
source reservation-service/.env
set +a
```

Declare the example topology once:

```bash
cd examples/rabbitmq-demo
../../.venv/bin/python bootstrap.py
```

In one terminal, start the consumer:

```bash
cd examples/rabbitmq-demo
../../.venv/bin/python consumer.py
```

In another terminal with the same environment loaded, publish a message:

```bash
cd examples/rabbitmq-demo
../../.venv/bin/python publisher.py
```

The consumer prints the JSON and acknowledges the delivery. Inspect the example
exchange, queue, bindings, consumer, and message counts at
`http://127.0.0.1:15672`.
