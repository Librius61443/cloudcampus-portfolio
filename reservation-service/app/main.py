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

# AI USAGE ACKNOWLEDGEMENTS
# The following code is overall directly based on resource-service\main.py,
# along with guidance from GitHub Copilot (GPT 5.4-mini).
#
# NOTE: The "Directly from Copilot" lines (e.g. lines 48, 60, etc.) denote changes
# made by Copilot in a cross-service sweeping fix near the end of implementation.

import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from uuid import uuid4

from fastapi import FastAPI

from .config import load_settings
from .database import DatabaseConnection
from .errors import ApplicationError, application_error_handler
from .rabbitmq import (
    ReservationEventPublisher,
    declare_rabbitmq_topology,
)
from .repository import ReservationRepository
from .resource_client import ResourceClient
from .routes import router
from .service import ReservationService
from .token_verifier import TokenVerifier


class _NoopPublisher:
    """Used while RABBITMQ_URL is unset; events are dropped."""

    def publish(self, event: object) -> None:
        return None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings = load_settings()
    resource_service_url = os.getenv("RESOURCE_SERVICE_URL", "http://resource-service:8001")
    resource_service_timeout_seconds = float(os.getenv("RESOURCE_SERVICE_TIMEOUT_SECONDS", "2.0"))

    connection = DatabaseConnection(settings)
    resource_client = None
    try:
        database = connection.connect()
        reservation_repository = ReservationRepository(database)
        reservation_repository.create_indexes()

        resource_client = ResourceClient(
            base_url=resource_service_url,
            timeout_seconds=resource_service_timeout_seconds,
        )

        if settings.rabbitmq_url:
            declare_rabbitmq_topology(settings.rabbitmq_url)
            publisher = ReservationEventPublisher(settings.rabbitmq_url)
        else:
            publisher = _NoopPublisher()

        app.state.repository = reservation_repository
        app.state.resource_client = resource_client
        app.state.reservation_service = ReservationService(
            repository=reservation_repository,
            resource_client=resource_client,
            id_factory=lambda: uuid4().hex,
            clock=lambda: datetime.now(UTC),
            event_publisher=publisher,
        )
        app.state.token_verifier = TokenVerifier(
            issuer=settings.oidc.issuer,
            audience=settings.oidc.audience,
            jwks_url=settings.oidc.jwks_url,
            timeout_seconds=settings.oidc.timeout_seconds,
        )

        yield
    finally:
        try:
            if resource_client is not None:
                resource_client.close()
        finally:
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
