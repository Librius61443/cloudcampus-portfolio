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

class ReservationService:
    def __init__(self, repository, resource_client, id_factory, clock, event_publisher=None):
        #Made with Copilot assistance (originally was just "this.___ = ___", not correct for Python)
        self.repository = repository
        self.resource_client = resource_client
        self.id_factory = id_factory
        self.clock = clock
        self.event_publisher = event_publisher

    def create_reservation(self, user_id, resource_id, slot):
        #Made with code skeleton, unrelated method example and guidance from Copilot
        if not user_id.strip():
            raise ValueError("user_id must exist")

        if not resource_id.strip():
            raise ValueError("resource_id must exist")

        if not self.resource_client.find_resource(resource_id): 
            raise ValueError("Resource does not exist")

        if self.repository.is_slot_occupied(resource_id, slot):
            raise ValueError("Resource slot is occupied")

        reservation = Reservation(
            reservation_id = self.id_factory(), #Directly from Copilot
            resource_id=resource_id,
            user_id=user_id,
            slot=slot,
            status=CONFIRMED
            created_at=self.clock() #Directly from Copilot
        )

        return self.repository.create(reservation)
    
    def get_reservation(self, reservation_id, user_id):
        #Made with code skeleton and guidance from Copilot
        reservation = self.repository.get_owned(reservation_id, user_id)
        if not reservation:
            raise ValueError("Reservation not found")
        return reservation
    
    def list_reservations(self, user_id, status=None, date_filter=None):
        #Made with code skeleton and guidance from Copilot
        return self.repository.list_owned(user_id=user_id, status=status, date_filter=date_filter)