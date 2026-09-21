"""CloudCampus Access Service HTTP composition root.

Preserve ``/health`` while assembling the configuration, MongoDB lifecycle,
Access repository, error handling, and read route introduced in later
Deliverable 2 sections. The Access Service reads Access records but does not
consume RabbitMQ messages or call the Access Provider.

Keep this HTTP entry point separate from ``app.worker_main``. Uvicorn runs
``app.main:app`` for the Access Service process; the Access Worker starts from
``python -m app.worker_main``.
"""

from fastapi import FastAPI

# TODO(deliverable-2): Replace the health-only application construction with
# the completed Access Service composition described above. Keep app.main:app
# as the entry point used by Uvicorn, Docker, and Compose.

app = FastAPI(
    title="CloudCampus Access Service",
    description="Starter application for the CloudCampus Access Service.",
    version="0.0.0-starter",
)


@app.get("/health", tags=["platform"])
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "access-service",
    }


# TODO(deliverable-3): Construct TokenVerifier only in the HTTP process. Do not
# add this user-authentication dependency to app.worker_main.
