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
