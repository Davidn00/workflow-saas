
"""Tests for application health endpoints."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_endpoint_returns_application_information() -> None:
    """The root endpoint exposes API metadata."""

    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["name"] == "WorkFlow SaaS"
    assert response.json()["docs"] == "/docs"
    assert response.json()["openapi"] == "/openapi.json"


def test_health_endpoint_returns_ok() -> None:
    """The health endpoint reports a running application."""

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_openapi_schema_is_available() -> None:
    """FastAPI exposes its OpenAPI schema."""

    response = client.get("/openapi.json")

    assert response.status_code == 200

    schema = response.json()

    assert schema["info"]["title"] == "WorkFlow SaaS"
    assert "/api/v1/health" in schema["paths"]
    assert "/api/v1/health/ready" in schema["paths"]
