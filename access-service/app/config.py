"""Environment configuration boundary for Access runtime processes.

TODO(deliverable-2): Define and validate the settings required by the Access
Service and Access Worker. Section 11 first requires the worker to load
``RABBITMQ_URL``. Later sections add the owned MongoDB and supplied Access
Provider settings.

This module reads configuration only. It must not open network or database
connections, declare RabbitMQ topology, or start either runtime process.
"""

# TODO(deliverable-3): Add OIDC settings for the Access HTTP process. Keep
# Worker settings separate so the broker consumer does not require Keycloak.

import os
from math import isfinite
from dataclasses import dataclass
from urllib.parse import urlparse, urlsplit

ACCESS_DATABASE = "access_db"

@dataclass(frozen=True)
class OIDCSettings:
    issuer: str
    audience: str
    jwks_url: str
    timeout_seconds: float

@dataclass(frozen=True)
class ServiceSettings:
    mongodb_uri: str
    mongodb_database: str
    oidc: OIDCSettings


@dataclass(frozen=True)
class WorkerSettings:
    mongodb_uri: str
    mongodb_database: str
    rabbitmq_url: str
    access_provider_url: str
    access_provider_timeout_seconds: float


def required_env(name: str) -> str:
    value = os.getenv(name)
    if value is None or not value.strip():
        raise ValueError(f"{name} is required")
    return value.strip()


def validate_url(name: str, value: str, schemes: set[str]) -> str:
    parsed = urlparse(value)
    if parsed.scheme not in schemes or not parsed.hostname:
        raise ValueError(f"{name} is invalid")
    return value


def load_mongodb_settings() -> tuple[str, str]:
    uri = validate_url(
        "MONGODB_URI",
        required_env("MONGODB_URI"),
        {"mongodb", "mongodb+srv"},
    )
    database = required_env("MONGODB_DATABASE")
    if database != ACCESS_DATABASE:
        raise ValueError("MONGODB_DATABASE must be access_db")
    return uri, database


def load_service_settings() -> ServiceSettings:
    uri, database = load_mongodb_settings()
    return ServiceSettings(
        mongodb_uri=uri,
        mongodb_database=database,
        oidc=load_oidc_settings(),
    )


def load_worker_settings() -> WorkerSettings:
    uri, database = load_mongodb_settings()
    provider_url = required_env("ACCESS_PROVIDER_URL")
    provider_url = validate_url("ACCESS_PROVIDER_URL", provider_url, {"http", "https"})
    rabbitmq_url = os.getenv("RABBITMQ_URL")
    if not rabbitmq_url:
        raise ValueError("RABBITMQ_URL is required")

    parsed = urlsplit(rabbitmq_url)
    if (
        parsed.scheme not in {"amqp", "amqps"}
        or not parsed.hostname
        or not parsed.username
        or not parsed.password
        or not parsed.path.strip("/")
    ):
        raise ValueError("RABBITMQ_URL must be an authenticated AMQP URL with a virtual host")
    try:
        _ = parsed.port
    except ValueError as error:
        raise ValueError("RABBITMQ_URL must contain a valid port") from error

    try:
        timeout = float(required_env("ACCESS_PROVIDER_TIMEOUT_SECONDS"))
    except ValueError as error:
        raise ValueError("ACCESS_PROVIDER_TIMEOUT_SECONDS must be a number") from error
    if not isfinite(timeout) or timeout <= 0:
        raise ValueError("ACCESS_PROVIDER_TIMEOUT_SECONDS must be positive and finite")

    return WorkerSettings(
        mongodb_uri=uri,
        mongodb_database=database,
        rabbitmq_url=rabbitmq_url,
        access_provider_url=provider_url,
        access_provider_timeout_seconds=timeout,
    )


def load_oidc_settings() -> OIDCSettings:
    issuer = required_env("OIDC_ISSUER")
    audience = required_env("OIDC_AUDIENCE")
    jwks_url = required_env("OIDC_JWKS_URL")
    
    jwks_url = validate_url("OIDC_JWKS_URL", jwks_url, {"http", "https"})

    try:
        timeout = float(required_env("OIDC_TIMEOUT_SECONDS"))
    except ValueError as error:
        raise ValueError("OIDC_TIMEOUT_SECONDS must be a number") from error

    if not isfinite(timeout) or timeout <= 0:
        raise ValueError("OIDC_TIMEOUT_SECONDS must be positive and finite")

    issuer = validate_url("OIDC_ISSUER", issuer, {"http", "https"})

    return OIDCSettings(
        issuer=issuer,
        audience=audience,
        jwks_url=jwks_url,
        timeout_seconds=timeout,
    )
