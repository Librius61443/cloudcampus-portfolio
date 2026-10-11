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

#AI USAGE ACKNOWLEDGEMENTS
#The following code is overall directly based on resource-service\main.py,
#along with guidance from GitHub Copilot (GPT 5.4-mini).
#
#NOTE: The "Directly from Copilot" lines (e.g. lines 48, 60, etc.) denote changes
#made by Copilot in a cross-service sweeping fix near the end of implementation.

import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from uuid import uuid4

from fastapi import FastAPI

from .config import load_settings
from .database import DatabaseConnection
from .errors import ApplicationError, application_error_handler
from .repository import ReservationRepository
from .resource_client import ResourceClient
from .routes import router
from .service import ReservationService


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings = load_settings()
    # Directly from Copilot: read the Compose-provided Resource Service settings here so the original startup path can build the outbound client instead of relying on missing app.state wiring.
    resource_service_url = os.getenv("RESOURCE_SERVICE_URL", "http://resource-service:8001")
    resource_service_timeout_seconds = float(
        os.getenv("RESOURCE_SERVICE_TIMEOUT_SECONDS", "2.0")
    )

    connection = DatabaseConnection(settings)
    database = connection.connect()

    repository = ReservationRepository(database)
    repository.create_indexes()

    # Directly from Copilot: publish the repository and composed ReservationService into app.state so the original route dependency can resolve a working service object.
    app.state.repository = repository
    resource_client = ResourceClient(
        base_url=resource_service_url,
        timeout_seconds=resource_service_timeout_seconds,
    )
    app.state.resource_client = resource_client
    app.state.reservation_service = ReservationService(
        repository,
        resource_client,
        lambda: uuid4().hex,
        lambda: datetime.now(UTC),
    )

    try:
        yield
    finally:
        # Directly from Copilot: close the owned HTTP client before the Mongo connection so the original shutdown path cleans up both resources explicitly.
        resource_client.close()
        connection.close()

app = FastAPI(
    title="CloudCampus Reservation Service",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_exception_handler(
    ApplicationError,
    application_error_handler,
)

app.include_router(router)

@app.get("/health", tags=["platform"])
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "reservation-service",
    }

# TODO(deliverable-3): Construct one supplied TokenVerifier during lifespan
# startup while preserving existing D1/D2 dependency composition.
