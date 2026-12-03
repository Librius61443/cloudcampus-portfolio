"""Resource Service environment configuration."""

# TODO(deliverable-3): Add OIDC_ISSUER, OIDC_AUDIENCE, OIDC_JWKS_URL, and a
# finite positive OIDC_TIMEOUT_SECONDS. Use supplied environment values.

import os
from dataclasses import dataclass
from math import isfinite
from urllib.parse import urlparse


@dataclass(frozen=True)
class Settings:
    mongodb_uri: str
    mongodb_database: str
    oidc_issuer: str
    oidc_audience: str
    oidc_jwks_url: str
    oidc_timeout_seconds: float


def load_settings() -> Settings:
    mongodb_uri = os.getenv("MONGODB_URI")
    mongodb_database = os.getenv("MONGODB_DATABASE")

    if not mongodb_uri:
        raise ValueError("MONGODB_URI is required")

    if not mongodb_database:
        raise ValueError("MONGODB_DATABASE is required")

    parsed = urlparse(mongodb_uri)

    if parsed.scheme not in {"mongodb", "mongodb+srv"}:
        raise ValueError("MONGODB_URI must use mongodb:// or mongodb+srv://")

    if mongodb_database != "resource_db":
        raise ValueError("Resource Service must use MONGODB_DATABASE=resource_db")

    oidc_issuer = os.getenv("OIDC_ISSUER", "").strip()
    oidc_audience = os.getenv("OIDC_AUDIENCE", "").strip()
    oidc_jwks_url = os.getenv("OIDC_JWKS_URL", "").strip()
    timeout_value = os.getenv("OIDC_TIMEOUT_SECONDS", "")

    if not oidc_issuer:
        raise ValueError("OIDC_ISSUER is required")

    if not oidc_audience:
        raise ValueError("OIDC_AUDIENCE is required")

    if not oidc_jwks_url:
        raise ValueError("OIDC_JWKS_URL is required")

    jwks_parsed = urlparse(oidc_jwks_url)

    if jwks_parsed.scheme not in {"http", "https"} or not jwks_parsed.netloc:
        raise ValueError("OIDC_JWKS_URL must be an absolute HTTP URL")

    try:
        oidc_timeout_seconds = float(timeout_value)
    except ValueError:
        raise ValueError("OIDC_TIMEOUT_SECONDS must be numeric") from None

    if not isfinite(oidc_timeout_seconds) or oidc_timeout_seconds <= 0:
        raise ValueError("OIDC_TIMEOUT_SECONDS must be finite and positive")

    return Settings(
        mongodb_uri=mongodb_uri,
        mongodb_database=mongodb_database,
        oidc_issuer=oidc_issuer,
        oidc_audience=oidc_audience,
        oidc_jwks_url=oidc_jwks_url,
        oidc_timeout_seconds=oidc_timeout_seconds,
    )
