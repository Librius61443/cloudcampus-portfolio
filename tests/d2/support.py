"""Small black-box helpers for student-authored Deliverable 2 tests."""

import json
import os
from collections.abc import Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from time import monotonic, sleep
from typing import Any
from urllib.parse import quote

# Directly from Copilot: use the declared httpx client so D2 helpers match the runtime dependency and can be imported in CI.
import httpx
import pika
from dotenv import dotenv_values

from tests.auth import auth_headers

ROOT_DIR = Path(__file__).resolve().parents[2]


def _settings() -> dict[str, str]:
    values = {
        key: value for key, value in dotenv_values(ROOT_DIR / ".env").items() if value is not None
    }
    values.update(os.environ)
    return values


def _rabbitmq_url() -> str:
    values = _settings()
    required = ("RABBITMQ_USERNAME", "RABBITMQ_PASSWORD", "RABBITMQ_VHOST")
    missing = [name for name in required if not values.get(name)]
    if missing:
        raise RuntimeError("missing RabbitMQ settings: " + ", ".join(missing))

    username = quote(values["RABBITMQ_USERNAME"], safe="")
    password = quote(values["RABBITMQ_PASSWORD"], safe="")
    virtual_host = quote(values["RABBITMQ_VHOST"], safe="")
    return f"amqp://{username}:{password}@127.0.0.1:5672/{virtual_host}"


def send_concurrent_reservation_requests(
    *,
    resource_id: str,
    slot: str,
    user_ids: Sequence[str],
    service_urls: Sequence[str] = (
        "http://127.0.0.1:8002",
        "http://127.0.0.1:8012",
    ),
    timeout_seconds: float = 5.0,
) -> list[httpx.Response]:
    """Submit synchronized reservations across the supplied service processes."""

    if not user_ids:
        raise ValueError("at least one user ID is required")
    if not service_urls:
        raise ValueError("at least one Reservation Service URL is required")

    tokens = {u: auth_headers(u) for u in user_ids}
    barrier = Barrier(len(user_ids))

    def submit(index_and_user: tuple[int, str]) -> httpx.Response:
        index, user_id = index_and_user
        service_url = service_urls[index % len(service_urls)].rstrip("/")
        barrier.wait(timeout=timeout_seconds)
        return httpx.post(
            f"{service_url}/reservations",
            headers=tokens[user_id],
            json={"resourceId": resource_id, "slot": slot},
            timeout=timeout_seconds,
        )

    indexed_users = list(enumerate(user_ids))
    with ThreadPoolExecutor(max_workers=len(indexed_users)) as executor:
        return list(executor.map(submit, indexed_users))


def publish_reservation_event(event: Mapping[str, object]) -> None:
    """Publish one fixed-contract reservation event to the course exchange."""

    event_type = event.get("eventType")
    routing_keys = {
        "ReservationConfirmed": "reservation.confirmed",
        "ReservationCancelled": "reservation.cancelled",
    }
    try:
        routing_key = routing_keys[event_type]
    except (KeyError, TypeError) as error:
        raise ValueError("eventType must identify a supported reservation event") from error

    connection = pika.BlockingConnection(pika.URLParameters(_rabbitmq_url()))
    try:
        channel = connection.channel()
        channel.basic_publish(
            exchange="reservation.events",
            routing_key=routing_key,
            body=json.dumps(dict(event)).encode("utf-8"),
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=pika.DeliveryMode.Persistent,
            ),
        )
    finally:
        connection.close()


def wait_for_access_status(
    *,
    reservation_id: str,
    username: str,
    expected_status: str,
    timeout_seconds: float = 10.0,
    access_service_url: str = "http://127.0.0.1:8003",
) -> dict[str, Any]:
    """Poll Access Service until the record reaches the expected status."""

    deadline = monotonic() + timeout_seconds
    last_status: str | None = None

    with httpx.Client(timeout=min(timeout_seconds, 5.0)) as client:
        while monotonic() < deadline:
            response = client.get(
                f"{access_service_url.rstrip('/')}/access/{reservation_id}",
                headers=auth_headers(username),
            )
            if response.status_code == 200:
                payload = response.json()
                if isinstance(payload, dict):
                    last_status = payload.get("status")
                    if last_status == expected_status:
                        return payload
            elif response.status_code != 404:
                response.raise_for_status()
            sleep(0.05)

    raise TimeoutError(
        f"access record {reservation_id} did not reach {expected_status}; "
        f"last status was {last_status}"
    )


def pause_access_provider(
    access_provider_url: str = "http://127.0.0.1:8004",
) -> None:
    """Pause later credential requests in the supplied Access Provider."""

    response = httpx.post(
        f"{access_provider_url.rstrip('/')}/_test/pause",
        timeout=5.0,
    )
    response.raise_for_status()


def release_access_provider(
    access_provider_url: str = "http://127.0.0.1:8004",
) -> None:
    """Release credential requests paused by the supplied Access Provider."""

    response = httpx.post(
        f"{access_provider_url.rstrip('/')}/_test/release",
        timeout=5.0,
    )
    response.raise_for_status()
