"""Reservation Service environment configuration.

Read and validate ``MONGODB_URI``, ``MONGODB_DATABASE``,
``RESOURCE_SERVICE_URL``, and ``RESOURCE_SERVICE_TIMEOUT_SECONDS`` as described
in handout Sections 9.8 and 12. The database name must be ``reservation_db``;
the dependency URL must be absolute HTTP/HTTPS; and the timeout must be finite
and greater than zero, with a default of 2.0 seconds.

Invalid configuration must stop application startup. Keep credentials outside
source code and images. This module validates values but does not connect to
MongoDB, call Resource Service, or construct the FastAPI application.

Deliverable 2 extension: load and validate the required ``RABBITMQ_URL`` used
by topology declaration and event publication. Do not construct a hostname or
embed broker credentials in Python code. See handout Section 9.
"""

# TODO(deliverable-3): Add OIDC_ISSUER, OIDC_AUDIENCE, OIDC_JWKS_URL, and a
# finite positive OIDC_TIMEOUT_SECONDS. Preserve all D1/D2 settings.
