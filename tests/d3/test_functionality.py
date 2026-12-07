"""Deliverable 3 student-authored functional tests.

Start the completed D3 Compose system before running this file. Test only
observable HTTP, command-line, Hadoop, and HDFS behavior. Do not import
application modules or depend on internal class names.

Required functions:
    test_mapper_produces_expected_records
    test_reducer_produces_expected_result
    test_small_hadoop_job_matches_expected_output
    test_reservation_confirmation_reaches_hdfs
    test_reservation_cancellation_reaches_hdfs
    test_missing_token_is_rejected
    test_user_cannot_manage_resources
    test_resource_manager_can_create_resource
    test_reservation_ownership_uses_token
    test_access_ownership_uses_token
"""

import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import httpx
from dotenv import dotenv_values

from tests.auth import auth_headers

ROOT = Path(__file__).resolve().parents[2]
RESOURCE_URL = "http://127.0.0.1:8001"
RESERVATION_URL = "http://127.0.0.1:8002"
ACCESS_URL = "http://127.0.0.1:8003"
LIVE_EVENTS = "/cloudcampus/events/reservations/live/*.ndjson"
HTTP_TIMEOUT = 5.0
EVENT_FIELDS = {
    "eventId",
    "eventType",
    "reservationId",
    "reservationVersion",
    "resourceId",
    "userId",
    "slot",
    "occurredAt",
}


def wait_for_queues():
    settings = {key: value for key, value in dotenv_values(ROOT / ".env").items() if value}
    settings.update(os.environ)
    username = settings.get("RABBITMQ_USERNAME")
    password = settings.get("RABBITMQ_PASSWORD")
    if not username or not password:
        raise RuntimeError("RabbitMQ credentials are missing from the root .env")

    management_url = settings.get("RABBITMQ_MANAGEMENT_URL", "http://127.0.0.1:15672").rstrip("/")
    required_keys = {"reservation.confirmed", "reservation.cancelled"}
    deadline = time.monotonic() + 60
    last_error = "queues not ready"
    with httpx.Client(auth=(username, password), timeout=HTTP_TIMEOUT) as client:
        while time.monotonic() < deadline:
            try:
                ready = True
                for queue in ("access.events", "analytics.events"):
                    queue_response = client.get(f"{management_url}/api/queues/cloudcampus/{queue}")
                    bindings_response = client.get(
                        f"{management_url}/api/bindings/cloudcampus/e/reservation.events/q/{queue}"
                    )
                    if queue_response.status_code == 404 or bindings_response.status_code == 404:
                        ready = False
                        last_error = f"{queue} or its bindings do not exist yet"
                        break
                    queue_response.raise_for_status()
                    bindings_response.raise_for_status()
                    routing_keys = {binding["routing_key"] for binding in bindings_response.json()}
                    if (
                        queue_response.json().get("consumers", 0) < 1
                        or not required_keys <= routing_keys
                    ):
                        ready = False
                        last_error = f"{queue} has no active consumer or is missing bindings"
                        break
                if ready:
                    return
            except httpx.RequestError as error:
                last_error = str(error)
            time.sleep(0.25)
    raise TimeoutError(f"RabbitMQ readiness timed out: {last_error}")


def resource_payload():
    return {
        "resourceId": f"d3-{uuid4().hex}",
        "name": "D3 Test Resource",
        "type": "room",
        "building": "Test Building",
        "capacity": 10,
        "features": [],
        "status": "ACTIVE",
    }


def create_resource():
    payload = resource_payload()
    response = httpx.post(
        f"{RESOURCE_URL}/resources",
        json=payload,
        headers=auth_headers("carol"),
        timeout=HTTP_TIMEOUT,
    )
    assert response.status_code == 201, response.text
    return payload["resourceId"]


def create_reservation(resource_id):
    wait_for_queues()
    slot = (
        (datetime.now(UTC) + timedelta(days=1))
        .replace(minute=0, second=0, microsecond=0)
        .strftime("%Y-%m-%dT%H:00:00Z")
    )
    response = httpx.post(
        f"{RESERVATION_URL}/reservations",
        json={"resourceId": resource_id, "slot": slot},
        headers={**auth_headers("alice"), "X-User-Id": "user-bob"},
        timeout=HTTP_TIMEOUT,
    )
    assert response.status_code == 201, response.text
    reservation = response.json()
    assert reservation["userId"] == "user-alice"
    return reservation


def wait_for_history(reservation_id, expected_types):
    deadline = time.monotonic() + 90
    last_error = "events not found"
    while time.monotonic() < deadline:
        try:
            result = subprocess.run(
                [str(ROOT / "scripts/d3/hdfs.sh"), "dfs", "-cat", LIVE_EVENTS],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=max(0.001, min(15, deadline - time.monotonic())),
            )
        except subprocess.TimeoutExpired:
            last_error = "HDFS inspection command timed out"
            continue
        if result.returncode == 0:
            documents = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
            events = [event for event in documents if event.get("reservationId") == reservation_id]
            if expected_types <= {event.get("eventType") for event in events}:
                return events
            last_error = (
                f"expected {expected_types}, found {[event.get('eventType') for event in events]}"
            )
        else:
            last_error = result.stderr.strip()
        time.sleep(0.25)
    raise TimeoutError(f"HDFS history for {reservation_id} timed out: {last_error}")


def assert_history_event(event, reservation, event_type, version):
    assert set(event) == EVENT_FIELDS
    assert event["eventType"] == event_type
    assert type(event["reservationVersion"]) is int
    assert event["reservationVersion"] == version
    assert isinstance(event["eventId"], str) and event["eventId"].strip()
    assert event["reservationId"] == reservation["reservationId"]
    assert event["resourceId"] == reservation["resourceId"]
    assert event["userId"] == "user-alice"
    assert event["slot"] == reservation["slot"]
    assert event["occurredAt"].endswith("Z")
    assert datetime.fromisoformat(
        event["occurredAt"].replace("Z", "+00:00")
    ).utcoffset() == timedelta(0)


def wait_for_granted_access(reservation_id):
    deadline = time.monotonic() + 60
    last_status = "not found"
    while time.monotonic() < deadline:
        response = httpx.get(
            f"{ACCESS_URL}/access/{reservation_id}",
            headers=auth_headers("alice"),
            timeout=HTTP_TIMEOUT,
        )
        if response.status_code == 200:
            record = response.json()
            last_status = record.get("status")
            if last_status == "GRANTED":
                return record
        elif response.status_code != 404:
            response.raise_for_status()
        time.sleep(0.25)
    raise TimeoutError(f"Access record {reservation_id} did not become GRANTED: {last_status}")


def test_mapper_produces_expected_records():
    events = [
        {
            "eventId": f"event-{version}",
            "eventType": event_type,
            "reservationId": "reservation-1",
            "reservationVersion": version,
            "resourceId": "room-204",
            "userId": "user-alice",
            "slot": "2035-01-14T13:00:00Z",
            "occurredAt": "2034-12-01T15:42:17Z",
        }
        for event_type, version in (("ReservationConfirmed", 1), ("ReservationCancelled", 2))
    ]
    result = subprocess.run(
        [sys.executable, str(ROOT / "analytics-worker/mapreduce/mapper.py")],
        input="".join(json.dumps(event) + "\n" for event in events),
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    )
    assert result.stdout == ('["room-204","2035-01-14"]\t1\t0\n["room-204","2035-01-14"]\t0\t1\n')


def test_reducer_produces_expected_result():
    records = (
        '["lab-101","2035-01-14"]\t1\t0\n'
        '["room-204","2035-01-14"]\t1\t0\n'
        '["room-204","2035-01-14"]\t1\t0\n'
        '["room-204","2035-01-14"]\t1\t0\n'
        '["room-204","2035-01-14"]\t0\t1\n'
    )
    result = subprocess.run(
        [sys.executable, str(ROOT / "analytics-worker/mapreduce/reducer.py")],
        input=records,
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    )
    assert result.stdout == "lab-101\t2035-01-14\t1\t0\t1\t0.000000\n" + (
        "room-204\t2035-01-14\t3\t1\t2\t0.333333\n"
    )


def test_small_hadoop_job_matches_expected_output():
    for action in ("run", "validate"):
        subprocess.run(
            [str(ROOT / "scripts/d3/analytics.sh"), action, "small"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=900,
            check=True,
        )


def test_reservation_confirmation_reaches_hdfs():
    reservation = create_reservation(create_resource())
    events = wait_for_history(reservation["reservationId"], {"ReservationConfirmed"})
    confirmations = [event for event in events if event["eventType"] == "ReservationConfirmed"]
    assert len(confirmations) == 1
    assert_history_event(confirmations[0], reservation, "ReservationConfirmed", 1)


def test_reservation_cancellation_reaches_hdfs():
    reservation = create_reservation(create_resource())
    reservation_id = reservation["reservationId"]
    response = httpx.post(
        f"{RESERVATION_URL}/reservations/{reservation_id}/cancel",
        headers=auth_headers("alice"),
        timeout=HTTP_TIMEOUT,
    )
    assert response.status_code == 200, response.text
    events = wait_for_history(reservation_id, {"ReservationConfirmed", "ReservationCancelled"})
    assert len(events) == 2
    by_type = {event["eventType"]: event for event in events}
    assert_history_event(by_type["ReservationConfirmed"], reservation, "ReservationConfirmed", 1)
    assert_history_event(by_type["ReservationCancelled"], reservation, "ReservationCancelled", 2)
    assert by_type["ReservationConfirmed"]["eventId"] != by_type["ReservationCancelled"]["eventId"]


def test_missing_token_is_rejected():
    response = httpx.get(f"{RESERVATION_URL}/reservations", timeout=HTTP_TIMEOUT)
    assert response.status_code == 401
    body = response.json()
    assert set(body) == {"error", "message", "details"}
    assert body["error"] == "AUTHENTICATION_REQUIRED"
    assert isinstance(body["message"], str) and body["message"]
    assert isinstance(body["details"], dict)
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_user_cannot_manage_resources():
    response = httpx.post(
        f"{RESOURCE_URL}/resources",
        json=resource_payload(),
        headers=auth_headers("alice"),
        timeout=HTTP_TIMEOUT,
    )
    assert response.status_code == 403
    assert response.json()["error"] == "FORBIDDEN"


def test_resource_manager_can_create_resource():
    payload = resource_payload()
    response = httpx.post(
        f"{RESOURCE_URL}/resources",
        json=payload,
        headers=auth_headers("carol"),
        timeout=HTTP_TIMEOUT,
    )
    assert response.status_code == 201, response.text
    assert response.json()["resourceId"] == payload["resourceId"]


def test_reservation_ownership_uses_token():
    reservation = create_reservation(create_resource())
    url = f"{RESERVATION_URL}/reservations/{reservation['reservationId']}"
    alice = httpx.get(url, headers=auth_headers("alice"), timeout=HTTP_TIMEOUT)
    assert alice.status_code == 200
    assert alice.json()["userId"] == "user-alice"
    bob = httpx.get(url, headers=auth_headers("bob"), timeout=HTTP_TIMEOUT)
    assert bob.status_code == 404
    assert bob.json()["error"] == "RESERVATION_NOT_FOUND"


def test_access_ownership_uses_token():
    reservation = create_reservation(create_resource())
    reservation_id = reservation["reservationId"]
    access = wait_for_granted_access(reservation_id)
    assert access["reservationId"] == reservation_id
    assert access["userId"] == "user-alice"
    bob = httpx.get(
        f"{ACCESS_URL}/access/{reservation_id}", headers=auth_headers("bob"), timeout=HTTP_TIMEOUT
    )
    assert bob.status_code == 404
    assert bob.json()["error"] == "ACCESS_NOT_FOUND"
