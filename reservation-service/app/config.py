"""Reservation Service environment configuration."""

# TODO(deliverable-3): Add OIDC_ISSUER, OIDC_AUDIENCE, OIDC_JWKS_URL, and a
# finite positive OIDC_TIMEOUT_SECONDS. Preserve all D1/D2 settings.

import os
from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Settings:
    mongodb_uri: str
    mongodb_database: str
    rabbitmq_url: str | None


def load_settings() -> Settings:
    mongodb_uri = os.getenv("MONGODB_URI")
    mongodb_database = os.getenv("MONGODB_DATABASE")
    rabbitmq_url = os.getenv("RABBITMQ_URL")

    if not mongodb_uri:
        raise ValueError("MONGODB_URI is required")

    if not mongodb_database:
        raise ValueError("MONGODB_DATABASE is required")

    parsed = urlsplit(mongodb_uri)

    if parsed.scheme not in {"mongodb", "mongodb+srv"}:
        raise ValueError("MONGODB_URI must use mongodb:// or mongodb+srv://")

    if mongodb_database != "reservation_db":
        raise ValueError("Reservation Service must use MONGODB_DATABASE=reservation_db")

    # RabbitMQ is optional until it is added to the Docker setup.
    if rabbitmq_url:
        parsed_rabbitmq_url = urlsplit(rabbitmq_url)
        if (
            parsed_rabbitmq_url.scheme not in {"amqp", "amqps"}
            or not parsed_rabbitmq_url.hostname
            or not parsed_rabbitmq_url.username
            or not parsed_rabbitmq_url.password
            or not parsed_rabbitmq_url.path.strip("/")
        ):
            raise ValueError("RABBITMQ_URL must be an authenticated AMQP URL with a virtual host")
        try:
            _ = parsed_rabbitmq_url.port
        except ValueError as error:
            raise ValueError("RABBITMQ_URL must contain a valid port") from error
    else:
        rabbitmq_url = None

    return Settings(
        mongodb_uri=mongodb_uri,
        mongodb_database=mongodb_database,
        rabbitmq_url=rabbitmq_url,
    )
