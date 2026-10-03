"""Reservation Service environment configuration."""

# TODO(deliverable-3): Add OIDC_ISSUER, OIDC_AUDIENCE, OIDC_JWKS_URL, and a
# finite positive OIDC_TIMEOUT_SECONDS. Preserve all D1/D2 settings.

import os
from dataclasses import dataclass
from urllib.parse import urlparse


@dataclass(frozen=True)
class Settings:
    mongodb_uri: str
    mongodb_database: str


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

    if mongodb_database != "reservation_db":
        raise ValueError("Reservation Service must use MONGODB_DATABASE=reservation_db")

    return Settings(
        mongodb_uri=mongodb_uri,
        mongodb_database=mongodb_database,
    )
