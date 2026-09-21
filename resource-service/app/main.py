"""CloudCampus Resource Service composition root.

Preserve ``/health`` while assembling configuration, database lifecycle,
repository initialization, error handling, and Resource routes. During FastAPI
startup, validate configuration, open MongoDB, create application indexes, and
store the repository in ``app.state``. Close the client during shutdown.

FastAPI lifespan is an asynchronous context manager because it participates in
the ASGI lifecycle. Synchronous PyMongo and ordinary ``def`` route functions
are permitted; students do not need to make every function async. Code before
the lifespan ``yield`` runs at startup and cleanup after it runs at shutdown.
See the Widget example and the starter guide for an unrelated working pattern.
"""

from fastapi import FastAPI

# TODO(deliverable-1): Replace the starter-only application construction with
# the completed composition described above. Keep app.main:app as the entry
# point used by Uvicorn, Docker, Compose, and automated assessment.

app = FastAPI(
    title="CloudCampus Resource Service",
    description="Starter application for the CloudCampus Resource Service.",
    version="0.0.0-starter",
)


@app.get("/health", tags=["platform"])
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "resource-service",
    }


# TODO(deliverable-3): Construct one supplied TokenVerifier during lifespan
# startup and place it in app.state for auth dependencies.
