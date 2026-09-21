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

# TODO(deliverable-3): Remove X-User-Id, require USER, and pass the verified
# subject to existing service methods. Never use the legacy header as fallback.
