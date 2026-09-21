"""Resource Service environment configuration.

Read and validate ``MONGODB_URI`` and ``MONGODB_DATABASE`` as described in
handout Section 12. The URI must use an approved MongoDB scheme and the database
name must be exactly ``resource_db``. Missing or invalid configuration must stop
application startup, and credentials must remain outside source code and
container images.

This module validates values but does not open MongoDB, define queries, create
indexes, or construct the FastAPI application.
"""

# TODO(deliverable-3): Add OIDC_ISSUER, OIDC_AUDIENCE, OIDC_JWKS_URL, and a
# finite positive OIDC_TIMEOUT_SECONDS. Use supplied environment values.
