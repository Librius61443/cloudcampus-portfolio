"""Resource Service application error contract.

Implement the application-generated error shape from handout Section 7.3:
``error`` and ``message`` are strings, and ``details`` is an object. Define a
controlled application exception and a FastAPI handler that returns this shape
for Resource Service 404 and 409 failures.

Required contextual identifiers in ``details`` are listed in handout Section 7.3.
FastAPI ``HTTPException`` normally adds an outer ``detail`` property, so it does not
by itself produce the required application-error object.

Keep FastAPI's standard 422 validation response. Never expose raw PyMongo
errors, tracebacks, credentials, connection strings, or environment values.
HTTP routes may raise controlled application failures; database translation
belongs in ``repository.py``.
"""

# TODO(deliverable-3): Support optional response headers on controlled errors
# so 401 responses can include WWW-Authenticate: Bearer.
