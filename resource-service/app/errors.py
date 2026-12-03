"""Resource Service application error contract.

Implement the application-generated error shape from handout Section 7.3:
``error`` and ``message`` are strings, and ``details`` is an object. Define a
controlled application exception and a FastAPI handler that returns this shape
for Resource Service 404 and 409 failures.

Required contextual identifiers in ``details`` are listed in handout Section 7.3.
FastAPI ``HTTPException`` normally adds an outer ``detail`` property, so it does not
by itself produce the required application-error object.

Keep FastAPI's standard 422 validation response. Never expose raw PyMongo
errors, tracebacks, credentials, connection strings, or environment values.
HTTP routes may raise controlled application failures; database translation
belongs in ``repository.py``.
"""

# TODO(deliverable-3): Support optional response headers on controlled errors
# so 401 responses can include WWW-Authenticate: Bearer.

from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class ApplicationErrorResponse(BaseModel):
    """Public error shape for controlled application failures."""

    error: str
    message: str
    details: dict[str, Any]


class ApplicationError(Exception):
    """Controlled application failure returned through the public API."""

    def __init__(
        self,
        *,
        status_code: int,
        error: str,
        message: str,
        details: dict[str, Any],
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)

        self.status_code = status_code
        self.error = error
        self.message = message
        self.details = details
        self.headers = headers or {}


async def application_error_handler(
    request: Request,
    exc: ApplicationError,
) -> JSONResponse:
    """Convert ApplicationError into the CloudCampus JSON error format."""

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.error,
            "message": exc.message,
            "details": exc.details,
        },
        headers= exc.headers,
    )
