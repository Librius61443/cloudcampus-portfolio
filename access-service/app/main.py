"""CloudCampus Access Service HTTP composition root.

Preserve ``/health`` while assembling the configuration, MongoDB lifecycle,
Access repository, error handling, and read route introduced in later
Deliverable 2 sections. The Access Service reads Access records but does not
consume RabbitMQ messages or call the Access Provider.

Keep this HTTP entry point separate from ``app.worker_main``. Uvicorn runs
``app.main:app`` for the Access Service process; the Access Worker starts from
``python -m app.worker_main``.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from .config import load_service_settings
from .database import AccessDatabase
from .errors import AccessApplicationError, access_application_error_handler
from .repository import AccessRepository
from .routes import router
from .token_verifier import TokenVerifier

# TODO(deliverable-2): Replace the health-only application construction with
# the completed Access Service composition described above. Keep app.main:app
# as the entry point used by Uvicorn, Docker, and Compose.


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = load_service_settings()
    database = AccessDatabase.connect(settings)
    repository = AccessRepository(database.database)

    try:
        repository.create_indexes()
        app.state.access_database = database
        app.state.access_repository = repository
        app.state.token_verifier = TokenVerifier(
            issuer=settings.oidc.issuer,
            audience=settings.oidc.audience,
            jwks_url=settings.oidc.jwks_url,
            timeout_seconds=settings.oidc.timeout_seconds,
        )

        yield

    finally:
        database.close()


app = FastAPI(
    title="CloudCampus Access Service",
    description="Starter application for the CloudCampus Access Service.",
    version="0.0.0-starter",
    lifespan=lifespan,
)

app.add_exception_handler(AccessApplicationError, access_application_error_handler)

app.include_router(router)


@app.get("/health", tags=["platform"])
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "access-service",
    }


# TODO(deliverable-3): Construct TokenVerifier only in the HTTP process. Do not
# add this user-authentication dependency to app.worker_main.
