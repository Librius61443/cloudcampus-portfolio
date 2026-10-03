"""CloudCampus Resource Service composition root."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .config import load_settings
from .database import DatabaseConnection
from .repository import ResourceRepository

# TODO(deliverable-1): Replace the starter-only application construction with
# the completed composition described above. Keep app.main:app as the entry
# point used by Uvicorn, Docker, Compose, and automated assessment.


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings = load_settings()

    connection = DatabaseConnection(settings)
    database = connection.connect()

    repository = ResourceRepository(database)
    repository.create_indexes()

    app.state.resource_repository = repository

    try:
        yield
    finally:
        connection.close()


app = FastAPI(
    title="CloudCampus Resource Service",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health", tags=["platform"])
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "resource-service",
    }


# TODO(deliverable-3): Construct one supplied TokenVerifier during lifespan
# startup and place it in app.state for auth dependencies.
