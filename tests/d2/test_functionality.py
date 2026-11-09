"""Deliverable 2 student-authored functional tests.

Implement the ten test functions named in Handout Section 20. Start the
completed D2 Compose system, including one Access Worker, before
running this file.

Test only the published HTTP and RabbitMQ contracts. Do not import application
modules from Resource Service, Reservation Service, or the Access component.
The small helpers in ``tests.d2.support`` are available for concurrency,
message publication, provider control, and bounded polling.

Required functions:
    test_concurrent_booking_has_one_winner
    test_confirmation_event_eventually_grants_access
    test_paused_provider_leaves_access_pending
    test_released_provider_eventually_grants_access
    test_cancellation_eventually_revokes_access
    test_access_requires_user_header
    test_access_hides_another_users_record
    test_duplicate_confirmation_is_idempotent
    test_duplicate_cancellation_is_idempotent
    test_unknown_access_returns_not_found
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

# Directly from Copilot: use the declared httpx client because the original httpx2 import prevented D2 test collection.
import httpx

from tests.d2.support import (
    pause_access_provider,
    publish_reservation_event,
    release_access_provider,
    send_concurrent_reservation_requests,
    wait_for_access_status,
)

from tests.d1.test_functionality import (
    TIMEOUT,
    create_resource,
    future_slot,
    reservation_client,
    resource_client,
    unique_id,
)

def test_concurrent_booking_has_one_winner() -> None:
    resource_id = unique_id("test_concurrent_booking_has_one_winner")
    
    with httpx.Client(
        base_url=RESOURCE_URL,
        timeout=TIMEOUT,
    ) as client:
        request_data = {
            "resourceId": resource_id,
            "type": "CLASSROOM",
            "building": "Main",
            "capacity": 30,
            "status": "ACTIVE",
            "name": "Test Classroom",
            "features": [],
        }

    with resource_client() as client:
        create_resource(client, resource_id)
    
    slot = future_slot()

    responses = send_concurrent_reservation_requests(
        resource_id=resource_id,
        slot=slot,
        user_ids=[
            "test_concurrent_booking_user_1",
            "test_concurrent_booking_user_2",
        ],
    )

    statuses = [response.status_code for response in responses]

    assert statuses.count(201) == 1
    assert statuses.count(409) == 1

def test_confirmation_event_eventually_grants_access() -> None:
    resource_id = unique_id("test_confirmation_event_eventually_grants_access")
    user_id = "test_confirmation_event_user"
    slot = future_slot()

    with resource_client() as client:
        create_resource(client, resource_id)

    reservation_data = {
        "resourceId": resource_id,
        "slot": slot,
    }

    with reservation_client() as client:
        response = client.post(
            "/reservations",
            json=reservation_data,
            headers={"X-User-Id": user_id},
        )
    
    assert response.status_code == 201
    reservation_id = response.json()["reservationId"]

    access_record = wait_for_access_status(
        reservation_id=reservation_id,
        user_id=user_id,
        expected_status="GRANTED",
    )

    expected_valid_until = (
        datetime.strptime(slot, "%Y-%m-%dT%H:00:00Z") + timedelta(hours=1)
    ).strftime("%Y-%m-%dT%H:00:00Z")

    assert access_record["reservationId"] == reservation_id
    assert access_record["userId"] == user_id
    assert access_record["resourceId"] == resource_id
    assert access_record["slot"] == slot
    assert access_record["validFrom"] == slot
    assert access_record["validUntil"] == expected_valid_until
    assert access_record["status"] == "GRANTED"
    assert isinstance(access_record["credentialId"], str)
    assert access_record["credentialId"].strip()

def test_paused_provider_leaves_access_pending() -> None:
    resource_id = unique_id("test_paused_provider_leaves_access_pending")
    user_id = "test_paused_provider_user"
    slot = future_slot()

    pause_access_provider()

    try:
        with resource_client() as client:
            create_resource(client, resource_id)

        reservation_data = {
            "resourceId": resource_id,
            "slot": slot,
        }

        with reservation_client() as client:
            response = client.post(
                "/reservations",
                json=reservation_data,
                headers={"X-User-Id": user_id},
            )

        assert response.status_code == 201
        reservation_id = response.json()["reservationId"]

        access_record = wait_for_access_status(
            reservation_id=reservation_id,
            user_id=user_id,
            expected_status="PENDING",
        )

        assert access_record["credentialId"] is None

    finally:
        release_access_provider()

def test_released_provider_eventually_grants_access() -> None:
    resource_id = unique_id("test_released_provider_eventually_grants_access")
    user_id = "test_released_provider_user"
    slot = future_slot()

    pause_access_provider()

    try:
        with resource_client() as client:
            create_resource(client, resource_id)

        reservation_data = {
            "resourceId": resource_id,
            "slot": slot,
        }

        with reservation_client() as client:
            response = client.post(
                "/reservations",
                json=reservation_data,
                headers={"X-User-Id": user_id},
            )

        assert response.status_code == 201
        reservation_id = response.json()["reservationId"]

        release_access_provider()

        access_record = wait_for_access_status(
            reservation_id=reservation_id,
            user_id=user_id,
            expected_status="GRANTED",
        )

        assert isinstance(access_record["credentialId"], str)
        assert access_record["credentialId"].strip()

    finally:
        release_access_provider()

def test_cancellation_eventually_revokes_access() -> None:
    resource_id = unique_id("test_cancellation_eventually_revokes_access")
    user_id = "test_cancellation_user"
    slot = future_slot()

    with resource_client() as client:
        create_resource(client, resource_id)

    reservation_data = {
        "resourceId": resource_id,
        "slot": slot,
    }

    with reservation_client() as client:
        response = client.post(
            "/reservations",
            json=reservation_data,
            headers={"X-User-Id": user_id},
        )
    
    assert response.status_code == 201
    reservation_id = response.json()["reservationId"]

    access_record = wait_for_access_status(
        reservation_id=reservation_id,
        user_id=user_id,
        expected_status="GRANTED",
    )

    with reservation_client() as client:
        response = client.post(
            f"/reservations/{reservation_id}/cancel",
            headers={"X-User-Id": user_id},
        )

    assert response.status_code == 200

    access_record = wait_for_access_status(
        reservation_id=reservation_id,
        user_id=user_id,
        expected_status="REVOKED",
    )

    assert access_record["status"] == "REVOKED"

def test_access_requires_user_header() -> None:
    reservation_id = unique_id("test_access_requires_user_header")

    with httpx.Client(
        base_url="http://127.0.0.1:8003",
        timeout=TIMEOUT,
    ) as client:
        response = client.get(
            f"/access/{reservation_id}",
        )
    
    assert response.status_code == 422

def test_access_hides_another_users_record() -> None:
    resource_id = unique_id("test_access_hides_another_users_record")
    user_id_1 = "reservation_owner"
    user_id_2 = "unauthorized_requester"
    slot = future_slot()

    with resource_client() as client:
        create_resource(client, resource_id)

    reservation_data = {
        "resourceId": resource_id,
        "slot": slot,
    }

    with reservation_client() as client:
        response = client.post(
            "/reservations",
            json=reservation_data,
            headers={"X-User-Id": user_id_1},
        )
    
    assert response.status_code == 201
    reservation_id = response.json()["reservationId"]

    wait_for_access_status(
        reservation_id=reservation_id,
        user_id=user_id_1,
        expected_status="GRANTED",
    )
    
    with httpx.Client(
        base_url="http://127.0.0.1:8003",
        timeout=TIMEOUT,
    ) as client:
        response = client.get(
            f"/access/{reservation_id}",
            headers={"X-User-Id": user_id_2},
        )

    assert response.status_code == 404
    assert response.json()["error"] == "ACCESS_NOT_FOUND"

def test_duplicate_confirmation_is_idempotent() -> None:
    resource_id = unique_id("test_duplicate_confirmation_is_idempotent")
    user_id = "test_duplicate_confirmation_user"
    slot = future_slot()

    with resource_client() as client:
        create_resource(client, resource_id)

    reservation_data = {
        "resourceId": resource_id,
        "slot": slot,
    }

    with reservation_client() as client:
        response = client.post(
            "/reservations",
            json=reservation_data,
            headers={"X-User-Id": user_id},
        )

    assert response.status_code == 201
    reservation_id = response.json()["reservationId"]

    first_access_record = wait_for_access_status(
        reservation_id=reservation_id,
        user_id=user_id,
        expected_status="GRANTED",
    )

    event = {
        "eventId": f"evt-{uuid4()}",
        "eventType": "ReservationConfirmed",
        "reservationId": reservation_id,
        "reservationVersion": 1,
        "resourceId": resource_id,
        "userId": user_id,
        "slot": slot,
        "occurredAt": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
    }

    publish_reservation_event(event)
    publish_reservation_event(event)

    second_access_record = wait_for_access_status(
        reservation_id=reservation_id,
        user_id=user_id,
        expected_status="GRANTED",
    )

    assert second_access_record["credentialId"] == first_access_record["credentialId"]

def test_duplicate_cancellation_is_idempotent() -> None:
    resource_id = unique_id("test_duplicate_cancellation_is_idempotent")
    user_id = "test_duplicate_cancellation_user"
    slot = future_slot()

    with resource_client() as client:
        create_resource(client, resource_id)

    reservation_data = {
        "resourceId": resource_id,
        "slot": slot,
    }

    with reservation_client() as client:
        response = client.post(
            "/reservations",
            json=reservation_data,
            headers={"X-User-Id": user_id},
        )

    assert response.status_code == 201
    reservation_id = response.json()["reservationId"]

    wait_for_access_status(
        reservation_id=reservation_id,
        user_id=user_id,
        expected_status="GRANTED",
    )

    with reservation_client() as client:
        response = client.post(
            f"/reservations/{reservation_id}/cancel",
            headers={"X-User-Id": user_id},
        )

    assert response.status_code == 200

    access_record = wait_for_access_status(
        reservation_id=reservation_id,
        user_id=user_id,
        expected_status="REVOKED",
    )

    event = {
        "eventId": f"evt-{uuid4()}",
        "eventType": "ReservationCancelled",
        "reservationId": reservation_id,
        "reservationVersion": 2,
        "resourceId": resource_id,
        "userId": user_id,
        "slot": slot,
        "occurredAt": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
    }

    publish_reservation_event(event)
    publish_reservation_event(event)

    second_access_record = wait_for_access_status(
        reservation_id=reservation_id,
        user_id=user_id,
        expected_status="REVOKED",
    )

    assert access_record["status"] == "REVOKED"
    assert second_access_record["status"] == "REVOKED"

def test_unknown_access_returns_not_found() -> None:
    reservation_id = unique_id("test_unknown_access_returns_not_found")

    with httpx.Client(
        base_url="http://127.0.0.1:8003",
        timeout=TIMEOUT,
    ) as client:
        response = client.get(
            f"/access/{reservation_id}",
            headers={"X-User-Id": "unknown_access_user"},
        )

    assert response.status_code == 404
    assert response.json()["error"] == "ACCESS_NOT_FOUND"
    