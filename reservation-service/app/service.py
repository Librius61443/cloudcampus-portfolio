"""Reservation Service business workflow and orchestration.

Coordinate ``ReservationRepository`` and the outbound Resource client without
containing FastAPI or PyMongo details. For creation, validate that the resource
exists and is active, check the sequential confirmed-slot invariant, assign an
opaque reservation ID, obtain ``userId`` from the caller, generate a UTC
``createdAt``, set ``CONFIRMED``, and persist only after all preconditions pass.

Also coordinate owned retrieval, owner-restricted listing, and cancellation.
Translate repository and dependency failures into business failures that
``routes.py`` maps to the documented 404, 409, and 503 responses. Keep ID and
clock dependencies replaceable so tests can be deterministic; exact class and
function signatures remain a team implementation choice.

Deliverable 2 extension: use MongoDB insertion as the final concurrent slot
decision. After a successful creation or first cancellation, construct the
corresponding validated lifecycle event and call the RabbitMQ publisher. A
rejected operation publishes nothing. See handout Sections 6, 7, and 10.
"""

# AI USAGE ACKNOWLEDGMENTS
# The following code is overall directly from GitHub Copilot (GPT 5.4-mini),
# but not without verbal instruction and code skeletons.
#
# NOTE: The "Directly from Copilot" lines (e.g. lines 54, 63, etc.) denote changes
# made by Copilot in a cross-service sweeping fix near the end of implementation.

from datetime import UTC

from .errors import ApplicationError
from .models import Reservation, ReservationStatus
from .resource_client import ResourceNotFoundError, ResourceStatus, ResourceUnavailableError

RESOURCE_NOT_FOUND = "RESOURCE_NOT_FOUND"
RESOURCE_DISABLED = "RESOURCE_DISABLED"
RESOURCE_SERVICE_UNAVAILABLE = "RESOURCE_SERVICE_UNAVAILABLE"
SLOT_UNAVAILABLE = "SLOT_UNAVAILABLE"
RESERVATION_NOT_FOUND = "RESERVATION_NOT_FOUND"
RESERVATION_ALREADY_CANCELLED = "RESERVATION_ALREADY_CANCELLED"


class ReservationService:
    def __init__(self, repository, resource_client, id_factory, clock, event_publisher=None):
        self.repository = repository
        self.resource_client = resource_client
        self.id_factory = id_factory
        self.clock = clock
        self.event_publisher = event_publisher

    def create_reservation(self, user_id, resource_id, slot):
        try:
            resource = self.resource_client.find_resource(resource_id)
        except ResourceNotFoundError:
            # Directly from Copilot: attach the resourceId details payload so the original 404 stays in the documented application-error shape instead of a bare exception.
            # raise ApplicationError(status_code=404, error=RESOURCE_NOT_FOUND, message="Resource not found")
            raise ApplicationError(
                status_code=404,
                error=RESOURCE_NOT_FOUND,
                message="Resource not found",
                details={"resourceId": resource_id},
            ) from None
        except ResourceUnavailableError:
            # Directly from Copilot: attach resource context to the dependency failure so the original 503 path is still a controlled application error.
            # raise ApplicationError(status_code=503, error=RESOURCE_SERVICE_UNAVAILABLE, message="Resource service unavailable")
            raise ApplicationError(
                status_code=503,
                error=RESOURCE_SERVICE_UNAVAILABLE,
                message="Resource service unavailable",
                details={"resourceId": resource_id},
            ) from None

        if resource.status == ResourceStatus.DISABLED:
            # Directly from Copilot: keep the disabled-resource branch as a controlled 409 with the required context, rather than letting the request crash.
            # raise ApplicationError(status_code=409, error=RESOURCE_DISABLED, message="Resource disabled")
            raise ApplicationError(
                status_code=409,
                error=RESOURCE_DISABLED,
                message="Resource disabled",
                details={"resourceId": resource_id},
            )

        if self.repository.is_slot_occupied(resource_id=resource_id, slot=slot):
            # Directly from Copilot: include resourceId and slot in the conflict details so the original occupied-slot check returns the documented 409 response.
            # raise ApplicationError(status_code=409, error=SLOT_UNAVAILABLE, message="Slot unavailable")
            raise ApplicationError(
                status_code=409,
                error=SLOT_UNAVAILABLE,
                message="Slot unavailable",
                details={
                    "resourceId": resource_id,
                    "slot": slot.astimezone(UTC).strftime("%Y-%m-%dT%H:00:00Z"),
                },
            )

        reservation = Reservation(
            reservation_id=self.id_factory(),
            resource_id=resource_id,
            user_id=user_id,
            # Directly from Copilot: format the slot exactly once at the boundary so the original public model and stored record stay aligned on the D1 UTC string contract.
            # slot=slot,
            slot=slot.astimezone(UTC).strftime("%Y-%m-%dT%H:00:00Z"),
            status=ReservationStatus.CONFIRMED,
            created_at=self.clock(),
        )

        return self.repository.create(reservation)

    def get_reservation(self, reservation_id, user_id):
        reservation = self.repository.get_owned(reservation_id=reservation_id, user_id=user_id)

        if not reservation:
            # Directly from Copilot: include both reservationId and userId so the original missing-reservation branch returns the documented 404 payload.
            # raise ApplicationError(status_code=404, error=RESERVATION_NOT_FOUND, message="Reservation not found")
            raise ApplicationError(
                status_code=404,
                error=RESERVATION_NOT_FOUND,
                message="Reservation not found",
                details={
                    "reservationId": reservation_id,
                    "userId": user_id,
                },
            )

        return reservation

    def list_reservations(self, user_id, status=None, date_filter=None):
        return self.repository.list_owned(user_id=user_id, status=status, date_filter=date_filter)

    def cancel_reservation(self, reservation_id, user_id):
        cancelled_reservation = self.repository.cancel_confirmed(
            reservation_id=reservation_id, user_id=user_id
        )

        if cancelled_reservation is None:
            if self.repository.get_owned(reservation_id=reservation_id, user_id=user_id) is None:
                # Directly from Copilot: preserve the not-found branch with the required details payload instead of a bare 404.
                # raise ApplicationError(status_code=404, error=RESERVATION_NOT_FOUND, message="Reservation not found")
                raise ApplicationError(
                    status_code=404,
                    error=RESERVATION_NOT_FOUND,
                    message="Reservation not found",
                    details={
                        "reservationId": reservation_id,
                        "userId": user_id,
                    },
                )
            # Directly from Copilot: preserve the already-cancelled branch with the same reservation/user context so the original business rule stays visible to clients.
            # raise ApplicationError(status_code=409, error=RESERVATION_ALREADY_CANCELLED, message="Reservation already cancelled")
            raise ApplicationError(
                status_code=409,
                error=RESERVATION_ALREADY_CANCELLED,
                message="Reservation already cancelled",
                details={
                    "reservationId": reservation_id,
                    "userId": user_id,
                },
            )

        return cancelled_reservation
