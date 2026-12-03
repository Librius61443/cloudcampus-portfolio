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

from typing import Annotated
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from .errors import AccessApplicationError
from .token_verifier import IdentityProviderUnavailableError, TokenVerificationError, VerifiedIdentity

bearer_scheme = HTTPBearer(auto_error=False, scheme_name="BearerAuth")

def get_current_identity(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> VerifiedIdentity:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AccessApplicationError(
            status_code=401,
            error="AUTHENTICATION_REQUIRED",
            message="Authentication is required.",
            details={},
            headers={"WWW-Authenticate": "Bearer"},
        )

    verifier = request.app.state.token_verifier

    try:
        return verifier.verify(credentials.credentials)

    except TokenVerificationError:
        raise AccessApplicationError(
            status_code=401,
            error="AUTHENTICATION_REQUIRED",
            message="Authentication is required.",
            details={},
            headers={"WWW-Authenticate": "Bearer"},
        ) from None

    except IdentityProviderUnavailableError:
        raise AccessApplicationError(
            status_code=503,
            error="IDENTITY_PROVIDER_UNAVAILABLE",
            message="The identity provider is unavailable.",
            details={},
        ) from None


def require_role(required_role: str):
    def role_checker(
        identity: Annotated[VerifiedIdentity, Depends(get_current_identity)],
    ) -> VerifiedIdentity:
        if required_role not in identity.roles:
            raise AccessApplicationError(
                status_code=403,
                error="FORBIDDEN",
                message=("The authenticated user is not permitted to perform this operation."),
                details={},
            )

        return identity
    return role_checker

require_user = require_role("USER")
require_resource_manager = require_role("RESOURCE_MANAGER")