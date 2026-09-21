"""Provider-independent HTTP authentication and role-authorization boundary.

TODO(deliverable-3): Implement the reusable FastAPI dependencies described in
handout Sections 22-25. Use the supplied ``TokenVerifier`` to authenticate an
HTTP Bearer credential and return ``VerifiedIdentity``. Translate controlled
verification failures to the exact 401 or 503 CloudCampus application errors,
and include ``WWW-Authenticate: Bearer`` on 401 responses.

Define role dependencies for ``USER`` and ``RESOURCE_MANAGER``. A valid
identity without the required role returns 403 ``FORBIDDEN``. Route and
business code must consume only ``VerifiedIdentity``; do not parse JWT claims,
call Keycloak, or depend on provider-specific claim structures here.

Obtain the process-owned verifier from ``request.app.state``. Keep this module
independent of repositories and domain workflows.
"""
