"""Access Service read-only HTTP API.

TODO(deliverable-2): Define an ``APIRouter`` with prefix ``/access`` and
implement only ``GET /access/{reservationId}`` from handout Section 15.
Require and validate the ``X-User-Id`` header, declare the exact Access
response model, and document the required 404 application-error response.

Obtain the Access repository through a FastAPI dependency and retrieve a record
using both ``reservationId`` and the requesting user. A missing record and a
record owned by another user must produce the same
``404 ACCESS_NOT_FOUND`` response.

Keep this adapter read-only and thin. MongoDB queries, client creation,
RabbitMQ consumption, provider calls, worker controls, and environment loading
do not belong here. ``main.py`` activates this router with
``include_router()``; definitions in this file are not public until included.
"""

# TODO(deliverable-3): Remove X-User-Id, require USER, and query by the verified
# subject while preserving concealed 404 ACCESS_NOT_FOUND behavior.

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request, status

from .errors import AccessApplicationError, ApplicationErrorResponse
from .models import AccessRecord
from .repository import AccessRepository
from .auth import require_user
from .token_verifier import VerifiedIdentity

router = APIRouter(prefix="/access", tags=["access"])


def get_repository(request: Request) -> AccessRepository:
    # Directly from Copilot: keep the repository dependency in the handout-defined routes module instead of adding an unrelated dependencies.py file.
    return request.app.state.access_repository

CurrentUser = Annotated[VerifiedIdentity, Depends(require_user)]

@router.get(
    "/{reservationId}",
    response_model=AccessRecord,
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "model": ApplicationErrorResponse
        },

        status.HTTP_403_FORBIDDEN: {
            "model": ApplicationErrorResponse
        },

        status.HTTP_404_NOT_FOUND: {
            "model": ApplicationErrorResponse
        },

        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": ApplicationErrorResponse
        },
    },
)

def get_access(
    reservationId: str,
    identity: CurrentUser,
    repository: Annotated[AccessRepository, Depends(get_repository)]
):
    record = repository.get_owned(reservationId, identity.subject)

    if record is None:
        raise AccessApplicationError(
            status_code=404,
            error="ACCESS_NOT_FOUND",
            message="The requested access record doesn't exist.",
            details={"reservationId": reservationId},
        )

    return record
