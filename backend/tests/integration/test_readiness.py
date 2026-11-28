
"""Integration-style tests for the readiness endpoint."""

from collections.abc import Generator
from typing import cast
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.v1.endpoints.health import get_db
from app.main import app


def override_get_db() -> Generator[Session, None, None]:
    """Provide a mocked database session."""

    session = cast(Session, MagicMock(spec=Session))
    session.execute.return_value = MagicMock()

    yield session


def test_readiness_returns_ready_when_dependencies_are_available() -> None:
    """Readiness succeeds when PostgreSQL and Redis respond."""

    app.dependency_overrides[get_db] = override_get_db

    try:
        with (
            patch(
                "app.api.v1.endpoints.health.get_settings"
            ) as settings_mock,
            patch(
                "app.api.v1.endpoints.health.Redis.from_url"
            ) as redis_mock,
        ):
            settings_mock.return_value.redis_url = "redis://localhost:6379/0"

            redis_client = MagicMock()
            redis_mock.return_value = redis_client

            response = TestClient(app).get("/api/v1/health/ready")

        assert response.status_code == 200
        assert response.json() == {"status": "ready"}

        redis_client.ping.assert_called_once()
        redis_client.close.assert_called_once()

    finally:
        app.dependency_overrides.clear()


def test_readiness_returns_503_when_redis_is_unavailable() -> None:
    """Readiness fails when Redis cannot be reached."""

    app.dependency_overrides[get_db] = override_get_db

    try:
        with (
            patch(
                "app.api.v1.endpoints.health.get_settings"
            ) as settings_mock,
            patch(
                "app.api.v1.endpoints.health.Redis.from_url"
            ) as redis_mock,
        ):
            settings_mock.return_value.redis_url = "redis://localhost:6379/0"

            redis_client = MagicMock()
            redis_client.ping.side_effect = ConnectionError("Redis unavailable")
            redis_mock.return_value = redis_client

            response = TestClient(app).get("/api/v1/health/ready")

        assert response.status_code == 503
        assert response.json()["error"]["code"] == "service_not_ready"

    finally:
        app.dependency_overrides.clear()
