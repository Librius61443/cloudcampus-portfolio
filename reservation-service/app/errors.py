"""Reservation Service application error contract.

Implement the application-generated error shape from handout Section 7.3:
``error`` and ``message`` are strings, and ``details`` is an object. Define a
controlled application exception and a FastAPI handler that returns this shape
for Reservation Service 404, 409, and 503 failures.

Required contextual identifiers in ``details`` are listed in handout Section 7.3.
FastAPI ``HTTPException`` normally adds an outer ``detail`` property, so it does not
by itself produce the required application-error object.

Keep FastAPI's standard 422 validation response. Never expose raw PyMongo or
HTTP-client errors, tracebacks, credentials, connection strings, or environment
values. Implement the shared public shape independently; do not import
Resource Service application code.
"""

# TODO(deliverable-3): Support optional response headers on controlled errors
# so 401 responses can include WWW-Authenticate: Bearer.
