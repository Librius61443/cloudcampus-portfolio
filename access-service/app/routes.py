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
