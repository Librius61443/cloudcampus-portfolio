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
#along with a select few line directly from GitHub Copilot (GPT 5.4-mini).

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .config import load_settings
from .database import DatabaseConnection
from .errors import ApplicationError, application_error_handler
from .repository import ReservationRepository
from .routes import router

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings = load_settings()

    connection = DatabaseConnection(settings)
    database = connection.connect()

    repository = ReservationRepository(database)
    repository.create_indexes()

    app.state.repository = repository

    try:
        yield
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
