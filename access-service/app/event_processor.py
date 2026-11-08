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

from .events import ReservationCancelledEvent, ReservationConfirmedEvent, ReservationLifecycleEvent
from .provider_client import AccessProviderClient, CredentialGenerationRequest
from .repository import AccessRepository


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