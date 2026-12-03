"""Access Service application-error contract.

TODO(deliverable-2): Define an Access-owned controlled application exception,
response model, and FastAPI exception handler that produce the D1
``error``/``message``/``details`` JSON structure. Section 15 requires
``404 ACCESS_NOT_FOUND`` for both a missing Access record and a record owned
by another user.

FastAPI's standard 422 validation response must remain unchanged. Do not expose
raw PyMongo errors, tracebacks, credentials, connection strings, collection
names, or index information. Repository lookup remains in ``repository.py``;
this module defines how controlled application failures become HTTP responses.
"""

# TODO(deliverable-3): Support optional response headers on controlled errors
# so 401 responses can include WWW-Authenticate: Bearer.

from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class AccessApplicationError(Exception):
    def __init__(
        self, 
        status_code: int, 
        error: str, 
        message: str, 
        details: dict[str, Any],
        headers: dict[str, str] | None = None,
    ):
        self.status_code = status_code
        self.error = error
        self.message = message
        self.details = details
        self.headers = headers or {}


class ApplicationErrorResponse(BaseModel):
    error: str
    message: str
    details: dict[str, Any]


async def access_application_error_handler(request: Request, exc: AccessApplicationError):
    response = ApplicationErrorResponse(
        error=exc.error,
        message=exc.message,
        details=exc.details,
    )
    

    return JSONResponse(
        status_code=exc.status_code,
        content=response.model_dump(),
        headers=exc.headers,
    )
