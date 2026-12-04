from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.main import app


def test_health_returns_service_status() -> None:
    mock_settings = MagicMock()
    mock_database = MagicMock()
    mock_database.database = MagicMock()

    with (
        patch(
            "app.main.load_service_settings",
            return_value=mock_settings,
        ),
        patch(
            "app.main.AccessDatabase.connect",
            return_value=mock_database,
        ),
        patch("app.main.AccessRepository") as mock_repository,
        patch("app.main.TokenVerifier") as mock_verifier,
    ):
        with TestClient(app) as client:
            response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "access-service",
    }

    mock_repository.return_value.create_indexes.assert_called_once()
    mock_database.close.assert_called_once()
    mock_verifier.assert_called_once()
