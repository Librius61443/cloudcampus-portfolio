"""Reservation Service REST API adapter.

Define an ``APIRouter`` with prefix ``/reservations`` and implement POST and GET
on ``/reservations``, GET on ``/reservations/{reservationId}``, and POST on
``/reservations/{reservationId}/cancel``. Require a non-blank ``X-User-Id``
header for every operation, declare request/response models, filters, paths,
success statuses, and documented error schemas from handout Section 9.

Retrieve the Reservation business service from ``app.state`` through a FastAPI
dependency. Keep routes thin: call ``service.py`` and translate business
failures to 404, 409, and 503 responses. MongoDB queries, Resource Service HTTP
calls, ID generation, clocks, and workflow sequencing do not belong here.
``main.py`` activates the router with ``include_router()``.
"""

# AI USAGE ACKNOWLEDGEMENTS
# The "Directly from Copilot" (GitHub Copilot, GPT 4.5-mini) lines (at line 167)
# to denote changes made by Copilot in a cross-service sweeping fix near the end of implementation.

# TODO(deliverable-3): Remove X-User-Id, require USER, and pass the verified
# subject to existing service methods. Never use the legacy header as fallback.

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request, status

from .auth import require_user
from .errors import ApplicationErrorResponse
from .models import Reservation, ReservationCreate, ReservationStatus
from .service import ReservationService
from .token_verifier import VerifiedIdentity

router = APIRouter(
    prefix="/reservations",
    tags=["reservations"],
)


def get_reservation_service(request: Request):
    return request.app.state.reservation_service


CurrentUser = Annotated[VerifiedIdentity, Depends(require_user)]
ReservationServiceDependency = Annotated[ReservationService, Depends(get_reservation_service)]


@router.post(
    "",
    response_model=Reservation,
    response_model_by_alias=True,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "model": ApplicationErrorResponse,
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ApplicationErrorResponse,
        },
        status.HTTP_404_NOT_FOUND: {
            "model": ApplicationErrorResponse,
        },
        status.HTTP_409_CONFLICT: {
            "model": ApplicationErrorResponse,
        },
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": ApplicationErrorResponse,
        },
    },
)
def create_reservation(
    reservation: ReservationCreate,
    identity: CurrentUser,
    service: ReservationServiceDependency,
) -> Reservation:
    return service.create_reservation(
        user_id=identity.subject,
        resource_id=reservation.resource_id,
        slot=reservation.slot,
    )


@router.get(
    "",
    response_model=list[Reservation],
    response_model_by_alias=True,
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ApplicationErrorResponse},
        status.HTTP_403_FORBIDDEN: {"model": ApplicationErrorResponse},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"model": ApplicationErrorResponse},
    },
)
def list_reservations(
    identity: CurrentUser,
    service: ReservationServiceDependency,
    reservation_status: Annotated[
        ReservationStatus | None,
        Query(alias="status"),
    ] = None,
    reservation_date: Annotated[
        date | None,
        Query(alias="date"),
    ] = None,
) -> list[Reservation]:
    return service.list_reservations(
        user_id=identity.subject,
        status=reservation_status,
        date_filter=reservation_date,
    )


@router.get(
    "/{reservationId}",
    response_model=Reservation,
    response_model_by_alias=True,
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "model": ApplicationErrorResponse,
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ApplicationErrorResponse,
        },
        status.HTTP_404_NOT_FOUND: {
            "model": ApplicationErrorResponse,
        },
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": ApplicationErrorResponse,
        },
    },
)
def get_reservation(
    reservation_id: Annotated[
        str,
        Path(
            alias="reservationId",
            min_length=1,
            pattern=r".*\S.*",
        ),
    ],
    identity: CurrentUser,
    service: ReservationServiceDependency,
) -> Reservation:
    return service.get_reservation(
        reservation_id=reservation_id,
        user_id=identity.subject,
    )


@router.post(
    "/{reservationId}/cancel",
    response_model=Reservation,
    response_model_by_alias=True,
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "model": ApplicationErrorResponse,
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ApplicationErrorResponse,
        },
        status.HTTP_404_NOT_FOUND: {
            "model": ApplicationErrorResponse,
        },
        status.HTTP_409_CONFLICT: {
            "model": ApplicationErrorResponse,
        },
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": ApplicationErrorResponse,
        },
    },
)
def cancel_reservation(
    reservation_id: Annotated[
        str,
        Path(
            alias="reservationId",
            min_length=1,
            pattern=r".*\S.*",
        ),
    ],
    identity: CurrentUser,
    service: ReservationServiceDependency,
) -> Reservation:
    # Directly from Copilot: expose the cancel endpoint that the original D1 contract expects, because the route table was missing it entirely.
    return service.cancel_reservation(
        reservation_id=reservation_id,
        user_id=identity.subject,
    )
