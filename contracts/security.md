# CloudCampus Deliverable 3 Security Contract

This document defines the fixed authentication and authorization contract for
Deliverable 3. Keycloak is the course-supplied OpenID Connect provider, but
CloudCampus application code depends only on the provider-independent
verification interface defined below.

## Responsibility boundary

The course supplies:

- a pinned and preconfigured Keycloak container;
- the `cloudcampus` realm, client, users, roles, and audience mapping;
- a local token-acquisition command;
- the complete token verifier;
- environment-variable templates; and
- this fixed security contract.

Students implement:

- FastAPI Bearer authentication dependencies;
- translation of verifier outcomes to the required API errors;
- role authorization;
- authenticated Reservation and Access ownership;
- protected-route OpenAPI metadata; and
- the required functional tests for the published security behavior.

Students do not administer Keycloak, parse Keycloak-specific claims in route
code, implement JWT cryptography, or call Keycloak administrative APIs.

## Fixed provider configuration

| Property | Value |
| --- | --- |
| Compose service | `keycloak` |
| Host HTTP endpoint | `http://127.0.0.1:8080` |
| Host health endpoint | `http://127.0.0.1:9000/health/ready` |
| Realm | `cloudcampus` |
| CLI client | `cloudcampus-cli` |
| API audience | `cloudcampus-api` |
| Signing algorithm | `RS256` |
| Access-token lifetime | 300 seconds |

The CLI client uses Direct Access Grants only to support deterministic local
and CI token acquisition. Production login UI, refresh tokens, and browser
sessions are outside scope.

## Fixed identities

| Login | Token subject | Roles |
| --- | --- | --- |
| `alice` | `user-alice` | `USER` |
| `bob` | `user-bob` | `USER` |
| `carol` | `manager-carol` | `USER`, `RESOURCE_MANAGER` |

Role names and casing are exact. Provider-internal roles are ignored by
CloudCampus.

Passwords are supplied through the uncommitted root `.env` file:

```text
KEYCLOAK_ADMIN_USERNAME
KEYCLOAK_ADMIN_PASSWORD
KEYCLOAK_ALICE_PASSWORD
KEYCLOAK_BOB_PASSWORD
KEYCLOAK_CAROL_PASSWORD
```

The realm import obtains user passwords from environment placeholders. No
actual password is committed.

## Provider-independent verification interface

Each protected HTTP service receives the same supplied interface:

```python
@dataclass(frozen=True)
class VerifiedIdentity:
    subject: str
    roles: frozenset[str]


class TokenVerificationError(Exception):
    pass


class IdentityProviderUnavailableError(Exception):
    pass


class TokenVerifier:
    def verify(self, token: str) -> VerifiedIdentity: ...
```

The verifier:

- accepts only `RS256`;
- obtains the signing key from the configured JWKS endpoint;
- validates signature, expiration, issuer, audience, and subject;
- requires a non-empty subject;
- normalizes provider roles into `frozenset[str]`;
- converts token and claim failures to `TokenVerificationError`; and
- converts JWKS connection failures and timeouts to
  `IdentityProviderUnavailableError`.

Only the supplied verifier knows how Keycloak represents realm roles.
Application authentication and authorization code uses only
`VerifiedIdentity.subject` and `VerifiedIdentity.roles`.

## Required service configuration

Protected HTTP processes use:

```text
OIDC_ISSUER
OIDC_AUDIENCE
OIDC_JWKS_URL
OIDC_TIMEOUT_SECONDS
```

The fixed issuer is:

```text
http://127.0.0.1:8080/realms/cloudcampus
```

The host-facing JWKS URL uses `127.0.0.1:8080`. Containers use the internal
service URL:

```text
http://keycloak:8080/realms/cloudcampus/protocol/openid-connect/certs
```

The issuer is compared with the token's `iss` claim; it is not necessarily
the network address used to fetch keys. The timeout must be finite and
positive.

The Access Worker does not require OIDC settings. Only the Access HTTP process
loads them.

## Authentication and authorization matrix

| Operation | Requirement |
| --- | --- |
| Every `GET /health` | Public |
| Every `GET /docs` and `GET /openapi.json` | Public |
| `GET /resources` | Public |
| `GET /resources/{resourceId}` | Public |
| `POST /resources` | Valid identity containing `RESOURCE_MANAGER` |
| `PATCH /resources/{resourceId}` | Valid identity containing `RESOURCE_MANAGER` |
| Every Reservation operation | Valid identity containing `USER` |
| `GET /access/{reservationId}` | Valid identity containing `USER` |

Resource reads remain public so Reservation-to-Resource validation does not
require a new service-to-service OAuth protocol.

Authorization is evaluated before protected business logic. Once authorization
succeeds, all existing D1/D2 validation and business outcomes remain unchanged.

## Trusted ownership

Deliverable 3 replaces the temporary identity convention:

```text
D1/D2: X-User-Id -> userId
D3: verified token subject -> userId
```

Reservation creation stores the verified subject. Reservation listing,
retrieval, and cancellation use it. Access retrieval uses it.

If `X-User-Id` is present, it is ignored. It is never a fallback identity.

For example:

```text
token subject: user-alice
X-User-Id: user-bob
trusted identity: user-alice
```

A request containing only `X-User-Id` fails authentication.

Ownership mismatches remain concealed:

- another user's Reservation returns `404 RESERVATION_NOT_FOUND`;
- another user's Access record returns `404 ACCESS_NOT_FOUND`.

## Error contracts

Missing, malformed, expired, incorrectly signed, wrong-issuer,
wrong-audience, or otherwise invalid authentication returns:

```http
401 Unauthorized
WWW-Authenticate: Bearer
```

```json
{
  "error": "AUTHENTICATION_REQUIRED",
  "message": "Authentication is required.",
  "details": {}
}
```

A valid identity missing the required role returns:

```http
403 Forbidden
```

```json
{
  "error": "FORBIDDEN",
  "message": "The authenticated user is not permitted to perform this operation.",
  "details": {}
}
```

A JWKS connection failure, timeout, or unusable provider response returns:

```http
503 Service Unavailable
```

```json
{
  "error": "IDENTITY_PROVIDER_UNAVAILABLE",
  "message": "The identity provider is unavailable.",
  "details": {}
}
```

The 401 response includes `WWW-Authenticate: Bearer`. The 403 and 503
responses do not.

## OpenAPI

The FastAPI security scheme name is `BearerAuth`, with OpenAPI type `http`
and scheme `bearer`.

Protected operations declare Bearer security and document the common 401, 403,
and 503 schemas as applicable. Public operations have no security requirement.
The request and successful-response schemas remain unchanged.

The final contracts are exported to the existing files:

```text
contracts/resource-service.openapi.json
contracts/reservation-service.openapi.json
contracts/access-service.openapi.json
```

## Compatibility

The `deliverable-1` and `deliverable-2` tags retain their historical
`X-User-Id` contracts. The D3 branch intentionally changes the live public
identity contract and does not support an insecure fallback.

D1/D2 repository, service, concurrency, messaging, Access-state, redelivery,
and ordering behavior remains required. Where D3 replaces the temporary user
header, verify the same behavior through authenticated requests.

## Excluded scope

Deliverable 3 does not require:

- Keycloak administration by students;
- a CloudCampus login, logout, or registration endpoint;
- refresh-token handling;
- browser login or a graphical frontend;
- custom password storage;
- MFA;
- TLS certificate administration or mTLS;
- service-to-service OAuth;
- authentication for RabbitMQ, MongoDB, Hadoop, or worker processes;
- provider introspection calls for every request;
- a custom authorization server; or
- a fallback to `X-User-Id`.
