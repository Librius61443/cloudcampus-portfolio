"""CloudCampus Reservation Service composition root.

Preserve ``/health`` while assembling configuration, MongoDB lifecycle,
Reservation repository, Resource HTTP client, business service, error handler,
and routes. During startup, validate configuration, open ``reservation_db``,
create application indexes, construct the outbound client and business service,
and store the service in ``app.state``. Close both HTTP and MongoDB clients
during shutdown.

FastAPI lifespan is an asynchronous context manager because it participates in
the ASGI lifecycle. Synchronous PyMongo, the synchronous HTTP client, and
ordinary ``def`` functions are permitted; students do not need to make every
layer async. Code before ``yield`` runs at startup and cleanup after it runs at
shutdown. See the Widget example and starter guide for a working pattern.

Deliverable 2 extension: declare the fixed RabbitMQ topology during lifespan
startup, construct the event publisher, and provide it to the Reservation
Service business workflow. The Access Worker starts only after this service is
healthy. See handout Sections 9 and 10.
"""

from fastapi import FastAPI

# TODO(deliverable-1): Replace the starter-only application construction with
# the completed composition described above. Keep app.main:app as the entry
# point used by Uvicorn, Docker, and Compose.

app = FastAPI(
    title="CloudCampus Reservation Service",
    description="Starter application for the CloudCampus Reservation Service.",
    version="0.0.0-starter",
)


@app.get("/health", tags=["platform"])
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "reservation-service",
    }


# TODO(deliverable-3): Construct one supplied TokenVerifier during lifespan
# startup while preserving existing D1/D2 dependency composition.
