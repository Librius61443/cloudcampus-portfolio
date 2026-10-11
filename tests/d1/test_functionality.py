from datetime import UTC

import httpx

RESOURCE_URL = "http://127.0.0.1:8001"
RESERVATION_URL = "http://127.0.0.1:8002"
TIMEOUT = 5.0


def resource_client():
    return httpx.Client(
        base_url=RESOURCE_URL,
        timeout=TIMEOUT,
    )


def reservation_client():
    return httpx.Client(
        base_url=RESERVATION_URL,
        timeout=TIMEOUT,
    )


def unique_id(prefix: str) -> str:
    """Return a unique identifier string with the given prefix."""
    from datetime import datetime

    return f"{prefix}-{datetime.now().strftime('%Y%m%d%H%M%S%f')}"


def future_slot(hours_from_now: int = 24) -> str:
    """Return an ISO 8601 UTC string for a future slot."""
    from datetime import datetime, timedelta

    future_time = datetime.now(UTC) + timedelta(hours=hours_from_now)
    return future_time.strftime("%Y-%m-%dT%H:00:00Z")


def create_resource(client, resource_id, status="ACTIVE"):
    """Create a resource with the given ID and status."""
    resource_data = {
        "resourceId": resource_id,
        "type": "CLASSROOM",
        "building": "Main",
        "capacity": 30,
        "status": status,
        "name": "Test Classroom",
        "features": [],
    }
    response = client.post("/resources", json=resource_data)
    assert response.status_code == 201
    return response.json()


def test_create_valid_resource() -> None:
    """Test creating a valid resource."""
    resource_id = unique_id("test_create_valid_resource")
    with resource_client() as client:
        request_data = {
            "resourceId": resource_id,
            "type": "CLASSROOM",
            "building": "Main",
            "capacity": 30,
            "status": "ACTIVE",
            "name": "Test Classroom",
            "features": [],
        }
        response = client.post("/resources", json=request_data)

    assert response.status_code == 201
    data = response.json()
    assert data["resourceId"] == resource_id
    assert data["name"] == "Test Classroom"
    assert data["type"] == "CLASSROOM"
    assert data["building"] == "Main"
    assert data["capacity"] == 30
    assert data["features"] == []
    assert data["status"] == "ACTIVE"


def test_reject_invalid_resource_capacity() -> None:
    """Test rejecting a resource with invalid capacity."""
    resource_id = unique_id("test_reject_invalid_resource_capacity")
    with resource_client() as client:
        request_data = {
            "resourceId": resource_id,
            "type": "CLASSROOM",
            "building": "Main",
            "capacity": -5,  # Invalid capacity
            "status": "ACTIVE",
            "name": "Test Classroom",
            "features": [],
        }
        response = client.post("/resources", json=request_data)
    assert response.status_code == 422  # Unprocessable Entity


def test_retrieve_created_resource() -> None:
    """Test retrieving a created resource."""
    resource_id = unique_id("test_retrieve_created_resource")

    with resource_client() as client:
        create_resource(client, resource_id)

        response = client.get(f"/resources/{resource_id}")

    assert response.status_code == 200
    data = response.json()
    assert data["resourceId"] == resource_id
    assert data["type"] == "CLASSROOM"
    assert data["building"] == "Main"
    assert data["capacity"] == 30
    assert data["status"] == "ACTIVE"


def test_filter_resources() -> None:
    """Test filtering resources by type and status."""
    resource_id1 = unique_id("test_filter_resources_1")
    resource_id2 = unique_id("test_filter_resources_2")
    with resource_client() as client:
        create_resource(client, resource_id1, status="ACTIVE")
        create_resource(client, resource_id2, status="DISABLED")

        response = client.get("/resources", params={"type": "CLASSROOM", "status": "ACTIVE"})

    assert response.status_code == 200
    data = response.json()
    assert any(r["resourceId"] == resource_id1 for r in data)
    assert all(r["status"] == "ACTIVE" for r in data)


def test_update_resource() -> None:
    """Test updating a resource's details."""
    resource_id = unique_id("test_update_resource")
    update_data = {
        "name": "Updated Classroom",
        "capacity": 40,
    }

    with resource_client() as client:
        create_resource(client, resource_id)

        response = client.patch(f"/resources/{resource_id}", json=update_data)
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Updated Classroom"
    assert data["capacity"] == 40


def test_create_reservation_for_active_resource() -> None:
    """Test creating a reservation for an active resource."""
    resource_id = unique_id("test_create_reservation_for_active_resource")
    with resource_client() as client:
        create_resource(client, resource_id, status="ACTIVE")
    slot = future_slot()
    reservation_data = {
        "resourceId": resource_id,
        "slot": slot,
    }
    with reservation_client() as client:
        response = client.post(
            "/reservations",
            json=reservation_data,
            headers={"X-User-Id": "user1"},
        )
    assert response.status_code == 201
    data = response.json()
    assert data["resourceId"] == resource_id
    assert data["slot"] == slot
    assert data["status"] == "CONFIRMED"


def test_reject_reservation_for_disabled_resource() -> None:
    """Test rejecting a reservation for a disabled resource."""
    resource_id = unique_id("test_reject_reservation_for_disabled_resource")
    with resource_client() as client:
        create_resource(client, resource_id, status="DISABLED")
    slot = future_slot()
    reservation_data = {
        "resourceId": resource_id,
        "slot": slot,
    }
    with reservation_client() as client:
        response = client.post(
            "/reservations", json=reservation_data, headers={"X-User-Id": "user1"}
        )
    assert response.status_code == 409  # Conflict
    assert response.json()["error"] == "RESOURCE_DISABLED"


def test_reject_occupied_slot() -> None:
    """Test rejecting a reservation for an already occupied slot."""
    resource_id = unique_id("test_reject_occupied_slot")

    with resource_client() as client:
        create_resource(client, resource_id, status="ACTIVE")

    slot = future_slot()

    reservation_data = {
        "resourceId": resource_id,
        "slot": slot,
    }

    with reservation_client() as client:
        response1 = client.post(
            "/reservations",
            json=reservation_data,
            headers={"X-User-Id": "user1"},
        )

        assert response1.status_code == 201

        response2 = client.post(
            "/reservations",
            json=reservation_data,
            headers={"X-User-Id": "user2"},
        )

    assert response2.status_code == 409
    assert response2.json()["error"] == "SLOT_UNAVAILABLE"


def test_list_only_requesting_user_reservations() -> None:
    """Test listing only the reservations of the requesting user."""
    resource_id = unique_id("test_list_only_requesting_user_reservations")
    with resource_client() as client:
        create_resource(client, resource_id)

    slot1 = future_slot(24)
    slot2 = future_slot(25)
    reservation_data1 = {
        "resourceId": resource_id,
        "slot": slot1,
    }
    reservation_data2 = {
        "resourceId": resource_id,
        "slot": slot2,
    }

    with reservation_client() as client:
        response1 = client.post(
            "/reservations", json=reservation_data1, headers={"X-User-Id": "user1"}
        )
        assert response1.status_code == 201

        response2 = client.post(
            "/reservations", json=reservation_data2, headers={"X-User-Id": "user2"}
        )
        assert response2.status_code == 201

        response_list_user1 = client.get("/reservations", headers={"X-User-Id": "user1"})

        assert response_list_user1.status_code == 200
        data = response_list_user1.json()

        assert any(r["reservationId"] == response1.json()["reservationId"] for r in data)

        assert all(r["userId"] == "user1" for r in data)


def test_cancel_reservation() -> None:
    resource_id = unique_id("test_cancel_reservation")

    with resource_client() as client:
        create_resource(client, resource_id)

    reservation_data = {
        "resourceId": resource_id,
        "slot": future_slot(),
    }

    with reservation_client() as client:
        response_create = client.post(
            "/reservations",
            json=reservation_data,
            headers={"X-User-Id": "user1"},
        )

        assert response_create.status_code == 201

        reservation_id = response_create.json()["reservationId"]

        response_cancel = client.post(
            f"/reservations/{reservation_id}/cancel",
            headers={"X-User-Id": "user1"},
        )

    assert response_cancel.status_code == 200
    assert response_cancel.json()["status"] == "CANCELLED"
