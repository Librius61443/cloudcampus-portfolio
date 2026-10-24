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
from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass(frozen=True)
class WorkerSettings:
    rabbitmq_url: str


def load_worker_settings() -> WorkerSettings:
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

    return WorkerSettings(rabbitmq_url=rabbitmq_url)
