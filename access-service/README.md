# Access Service Scaffold

This directory is the student-owned Access project scaffold for Deliverable 2.
The supplied `app/provider_client.py` is complete and must not be modified or
replaced.

The supplied Access runtime module boundaries are:

| Path | Responsibility you implement |
| --- | --- |
| `app/main.py` | Preserve the health endpoint and assemble the Access HTTP Service. |
| `app/config.py` | Validate configuration for the Access runtime processes. |
| `app/database.py` | Own each process's authorized Access MongoDB connection lifecycle. |
| `app/errors.py` | Produce controlled Access application-error responses. |
| `app/models.py` | Define and validate the exact Access application record. |
| `app/events.py` | Independently model and decode the fixed lifecycle-event contract. |
| `app/repository.py` | Own the Access collection, indexes, persistence, and atomic state transitions. |
| `app/routes.py` | Declare the read-only Access HTTP API and its request validation. |
| `app/event_processor.py` | Apply the Access state machine and coordinate the repository and supplied provider client. |
| `app/rabbitmq_consumer.py` | Own the long-lived connection to `access.events`, decode deliveries, call the event processor, and ACK successful work. |
| `app/worker_main.py` | Construct the worker dependencies and start the Access Worker process. |

These files contain guidance only. They do not provide completed event models,
Access record models, consumer code, acknowledgement behavior, persistence, or
state-machine processing. Reservation Service owns the topology declaration.

The completed worker runs from this directory with:

```bash
../.venv/bin/python -m app.worker_main
```

The Access HTTP Service uses `app/main.py` as a separate entry point. Its
supplied health-only application and test run before Access persistence or
routes are implemented.

<!-- Directly from Copilot: document the completed Compose wiring instead of describing the D2 services as temporary placeholders. -->
The supplied Dockerfile and pinned requirements support both runtime roles.
`infrastructure/compose.d2-support.yaml` supplies the Access Service and
Access Worker configuration, health checks, and dependencies used by the D2
Compose script.

Copy `.env.example` to the ignored `.env` only for host or PyCharm execution.
Compose uses values from the repository-root environment template. Do not
import Reservation Service modules into this project. Reservation Service and
Access Worker share `contracts/reservation-events.md`, not Python source code.

`app/auth.py` and `app/token_verifier.py` belong to Deliverable 3. Do not
implement or modify them during Deliverable 2.
