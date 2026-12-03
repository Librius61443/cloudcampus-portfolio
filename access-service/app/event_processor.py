"""Access lifecycle-event business logic.

TODO(deliverable-2): Implement the Access event processor defined by handout
Section 17. It receives one validated confirmation or cancellation event,
applies every outcome in the authoritative state table, coordinates atomic
operations through the Access repository, and calls the supplied
``AccessProviderClient`` only when credential generation is required.

Confirmation processing must use the event's existing ``eventId`` as the
provider idempotency key. Treat completed duplicate events as successful no-op
outcomes and resume a redelivered confirmation that finds ``PENDING`` version
1.

This object is the business-logic part of the Access Worker. It is not the HTTP
Access Service and not another operating-system process. It must not send
RabbitMQ acknowledgements, receive delivery tags, declare topology, query
MongoDB directly, define HTTP routes, or call the provider's test controls.
"""

from datetime import timedelta

from .events import (
    ReservationCancelledEvent,
    ReservationConfirmedEvent,
    ReservationLifecycleEvent,
)
from .models import AccessRecord, AccessStatus
from .provider_client import AccessProviderClient, CredentialGenerationRequest
from .repository import AccessRepository, AccessReservationIdConflictError


class AccessEventProcessor:
    def __init__(
        self,
        repository: AccessRepository,
        provider_client: AccessProviderClient,
    ) -> None:
        self.repository = repository
        self.provider_client = provider_client

    def process(self, event: ReservationLifecycleEvent) -> None:
        if isinstance(event, ReservationConfirmedEvent):
            self._process_confirmation(event)
            return
        
        if isinstance(event, ReservationCancelledEvent):
            self._process_cancellation(event)
            return
        
        raise TypeError("Unsupported reservation event")

    def _process_confirmation(
        self, 
        event: ReservationConfirmedEvent,
    ) -> None:
        existing = self.repository.get_owned(event.reservation_id, event.user_id)

        if existing is None:
            pending = AccessRecord(
                reservation_id=event.reservation_id,
                user_id=event.user_id,
                resource_id=event.resource_id,
                slot=event.slot,
                valid_from=event.slot,
                valid_until=event.slot + timedelta(hours=1),
                status=AccessStatus.PENDING,
                reservation_version=1,
            )
            # Directly from Copilot: tolerate a duplicate delivery racing another worker by re-reading the unique reservation record instead of failing the message.
            try:
                existing = self.repository.create(pending)
            except AccessReservationIdConflictError:
                existing = self.repository.get_owned(event.reservation_id, event.user_id)
                if existing is None:
                    raise
        
        if existing.status == AccessStatus.GRANTED:
            return
        
        if existing.status == AccessStatus.REVOKED:
            return

        # Directly from Copilot: construct the provider request with its published camel-case aliases because the original snake-case keywords were rejected by the strict provider model.
        request = CredentialGenerationRequest.model_validate(
            {
                "reservationId": event.reservation_id,
                "userId": event.user_id,
                "resourceId": event.resource_id,
                "validFrom": event.slot,
                "validUntil": event.slot + timedelta(hours=1),
            }
        )

        result = self.provider_client.generate_credential(
            idempotency_key=event.event_id,
            request=request,
        )

        # Directly from Copilot: persist the provider result after generation so PENDING records reach GRANTED and duplicate deliveries retain the same credential.
        self.repository.grant(
            reservation_id=event.reservation_id,
            user_id=event.user_id,
            credential_id=result.credential_id,
        )

    def _process_cancellation(
        self, 
        event: ReservationCancelledEvent,
    ) -> None:
        existing = self.repository.get_owned(event.reservation_id, event.user_id)

        if existing is None:
            return
        
        if existing.status == AccessStatus.REVOKED:
            return

        self.repository.revoke(
            reservation_id=event.reservation_id, 
            user_id=event.user_id,
        )
