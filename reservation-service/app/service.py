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

from datetime import UTC
from uuid import uuid4

from .errors import ApplicationError
from .events import ReservationCancelledEvent, ReservationConfirmedEvent
from .models import Reservation, ReservationStatus
from .repository import ReservationIdConflictError, SlotConflictError
from .resource_client import ResourceNotFoundError, ResourceStatus, ResourceUnavailableError

RESOURCE_NOT_FOUND = "RESOURCE_NOT_FOUND"
RESOURCE_DISABLED = "RESOURCE_DISABLED"
RESOURCE_SERVICE_UNAVAILABLE = "RESOURCE_SERVICE_UNAVAILABLE"
SLOT_UNAVAILABLE = "SLOT_UNAVAILABLE"
RESERVATION_ID_CONFLICT = "RESERVATION_ID_CONFLICT"
RESERVATION_NOT_FOUND = "RESERVATION_NOT_FOUND"
RESERVATION_ALREADY_CANCELLED = "RESERVATION_ALREADY_CANCELLED"


class ReservationService:
    def __init__(
        self,
        repository,
        resource_client,
        id_factory,
        clock,
        event_publisher,
    ):
        self.repository = repository
        self.resource_client = resource_client
        self.id_factory = id_factory
        self.clock = clock
        self.event_publisher = event_publisher

    def create_reservation(self, user_id, resource_id, slot):
        try:
            resource = self.resource_client.find_resource(resource_id)
        except ResourceNotFoundError:
            # raise ApplicationError(status_code=404, error=RESOURCE_NOT_FOUND, message="Resource not found")
            raise ApplicationError(
                status_code=404,
                error=RESOURCE_NOT_FOUND,
                message="Resource not found",
                details={"resourceId": resource_id},
            ) from None
        except ResourceUnavailableError:
            # raise ApplicationError(status_code=503, error=RESOURCE_SERVICE_UNAVAILABLE, message="Resource service unavailable")
            raise ApplicationError(
                status_code=503,
                error=RESOURCE_SERVICE_UNAVAILABLE,
                message="Resource service unavailable",
                details={"resourceId": resource_id},
            ) from None

        if resource.status == ResourceStatus.DISABLED:
            # raise ApplicationError(status_code=409, error=RESOURCE_DISABLED, message="Resource disabled")
            raise ApplicationError(
                status_code=409,
                error=RESOURCE_DISABLED,
                message="Resource disabled",
                details={"resourceId": resource_id},
            )

        slot_string = slot.astimezone(UTC).strftime("%Y-%m-%dT%H:00:00Z")
        if self.repository.is_slot_occupied(resource_id=resource_id, slot=slot):
            # raise ApplicationError(status_code=409, error=SLOT_UNAVAILABLE, message="Slot unavailable")
            raise ApplicationError(
                status_code=409,
                error=SLOT_UNAVAILABLE,
                message="Slot unavailable",
                details={
                    "resourceId": resource_id,
                    "slot": slot_string,
                },
            )

        reservation = Reservation(
            reservation_id=self.id_factory(),
            resource_id=resource_id,
            user_id=user_id,
            # slot=slot,
            slot=slot_string,
            status=ReservationStatus.CONFIRMED,
            created_at=self.clock(),
        )

        try:
            stored = self.repository.create_confirmed(reservation)
        except SlotConflictError:
            raise ApplicationError(
                status_code=409,
                error=SLOT_UNAVAILABLE,
                message="Slot unavailable",
                details={
                    "resourceId": resource_id,
                    "slot": slot_string,
                },
            ) from None
        except ReservationIdConflictError:
            raise ApplicationError(
                status_code=409,
                error=RESERVATION_ID_CONFLICT,
                message="Reservation identifier already exists",
                details={"reservationId": reservation.reservation_id},
            ) from None

        # Build event AFTER successful insert
        event = ReservationConfirmedEvent(
            eventId=f"evt-{uuid4()}",
            eventType="ReservationConfirmed",
            reservationId=stored.reservation_id,
            reservationVersion=1,
            resourceId=stored.resource_id,
            userId=stored.user_id,
            slot=stored.slot,
            occurredAt=self.clock(),
        )

        # Publish after database success
        self.event_publisher.publish(event)

        # Return public D1 response
        return reservation

    def get_reservation(self, reservation_id, user_id):
        reservation = self.repository.get_owned(reservation_id=reservation_id, user_id=user_id)

        if not reservation:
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

        event = ReservationCancelledEvent(
            eventId=f"evt-{uuid4()}",
            eventType="ReservationCancelled",
            reservationId=cancelled_reservation.reservation_id,
            reservationVersion=2,
            resourceId=cancelled_reservation.resource_id,
            userId=cancelled_reservation.user_id,
            slot=cancelled_reservation.slot,
            occurredAt=self.clock(),
        )

        self.event_publisher.publish(event)

        return cancelled_reservation
