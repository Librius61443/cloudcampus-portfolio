"""Course-supplied provider-independent OIDC access-token verification."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from math import isfinite
from threading import Lock
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

import jwt
from jwt import InvalidTokenError, PyJWKSet

SUPPORTED_ALGORITHM = "RS256"
CLOUDCAMPUS_ROLES = frozenset({"USER", "RESOURCE_MANAGER"})


@dataclass(frozen=True)
class VerifiedIdentity:
    """Provider-independent identity used by CloudCampus authorization code."""

    subject: str
    roles: frozenset[str]


class TokenVerificationError(Exception):
    """Raised when a token is missing required validity or identity properties."""


class IdentityProviderUnavailableError(Exception):
    """Raised when signing keys cannot be obtained from the identity provider."""


class _Response(Protocol):
    def __enter__(self) -> _Response: ...

    def __exit__(self, *arguments: object) -> None: ...

    def read(self) -> bytes: ...


OpenFunction = Callable[..., _Response]
KeyResolver = Callable[[str], Any]


class _JWKSKeyResolver:
    """Resolve signing keys from one bounded, process-local JWKS cache."""

    def __init__(
        self,
        *,
        jwks_url: str,
        timeout_seconds: float,
        open_url: OpenFunction = urlopen,
    ) -> None:
        parsed_url = urlparse(jwks_url)
        if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
            raise ValueError("jwks_url must be an absolute HTTP URL")
        if not isfinite(timeout_seconds) or timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be a finite positive number")

        self._jwks_url = jwks_url
        self._timeout_seconds = timeout_seconds
        self._open_url = open_url
        self._keys: dict[str, Any] = {}
        self._lock = Lock()

    @staticmethod
    def _token_key_id(token: str) -> str:
        try:
            header = jwt.get_unverified_header(token)
        except InvalidTokenError as error:
            raise TokenVerificationError("Token header is invalid") from error

        if header.get("alg") != SUPPORTED_ALGORITHM:
            raise TokenVerificationError("Token signing algorithm is not supported")

        key_id = header.get("kid")
        if not isinstance(key_id, str) or not key_id:
            raise TokenVerificationError("Token header does not identify a signing key")
        return key_id

    def _fetch_keys(self) -> dict[str, Any]:
        request = Request(
            self._jwks_url,
            headers={"Accept": "application/json"},
            method="GET",
        )
        try:
            with self._open_url(request, timeout=self._timeout_seconds) as response:
                payload = json.loads(response.read())
        except HTTPError as error:
            raise IdentityProviderUnavailableError(
                f"JWKS endpoint returned HTTP {error.code}"
            ) from error
        except (TimeoutError, URLError, OSError) as error:
            raise IdentityProviderUnavailableError("JWKS endpoint is unavailable") from error
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise IdentityProviderUnavailableError(
                "JWKS endpoint returned unusable JSON"
            ) from error

        if not isinstance(payload, dict):
            raise IdentityProviderUnavailableError("JWKS endpoint returned unusable JSON")

        try:
            key_set = PyJWKSet.from_dict(payload)
        except (InvalidTokenError, KeyError, TypeError, ValueError) as error:
            raise IdentityProviderUnavailableError(
                "JWKS endpoint returned an unusable key set"
            ) from error

        keys = {
            key.key_id: key.key
            for key in key_set.keys
            if isinstance(key.key_id, str) and key.key_id
        }
        if not keys:
            raise IdentityProviderUnavailableError("JWKS endpoint returned no usable signing keys")
        return keys

    def resolve(self, token: str) -> Any:
        key_id = self._token_key_id(token)

        with self._lock:
            cached = self._keys.get(key_id)
            if cached is not None:
                return cached

            self._keys = self._fetch_keys()
            resolved = self._keys.get(key_id)
            if resolved is None:
                raise TokenVerificationError("Token signing key is unknown")
            return resolved


class TokenVerifier:
    """Verify one OIDC access token and return a stable CloudCampus identity."""

    def __init__(
        self,
        *,
        issuer: str,
        audience: str,
        jwks_url: str,
        timeout_seconds: float,
        _key_resolver: KeyResolver | None = None,
    ) -> None:
        if not issuer.strip():
            raise ValueError("issuer must not be blank")
        if not audience.strip():
            raise ValueError("audience must not be blank")

        self._issuer = issuer
        self._audience = audience
        resolver = _JWKSKeyResolver(
            jwks_url=jwks_url,
            timeout_seconds=timeout_seconds,
        )
        self._key_resolver = _key_resolver or resolver.resolve

    @staticmethod
    def _roles(claims: dict[str, Any]) -> frozenset[str]:
        realm_access = claims.get("realm_access", {})
        if not isinstance(realm_access, dict):
            raise TokenVerificationError("Token role claims are invalid")

        roles = realm_access.get("roles", [])
        if not isinstance(roles, list) or not all(isinstance(role, str) for role in roles):
            raise TokenVerificationError("Token role claims are invalid")

        return frozenset(roles) & CLOUDCAMPUS_ROLES

    def verify(self, token: str) -> VerifiedIdentity:
        """Validate a signed token and normalize its trusted identity data."""

        if not isinstance(token, str) or not token.strip():
            raise TokenVerificationError("Token must not be blank")

        key = self._key_resolver(token)
        try:
            claims = jwt.decode(
                token,
                key=key,
                algorithms=[SUPPORTED_ALGORITHM],
                audience=self._audience,
                issuer=self._issuer,
                options={"require": ["exp", "iss", "aud", "sub"]},
            )
        except InvalidTokenError as error:
            raise TokenVerificationError("Token validation failed") from error

        subject = claims.get("sub")
        if not isinstance(subject, str) or not subject.strip():
            raise TokenVerificationError("Token subject is invalid")

        return VerifiedIdentity(
            subject=subject,
            roles=self._roles(claims),
        )
