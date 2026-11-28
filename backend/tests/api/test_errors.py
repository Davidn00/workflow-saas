
"""Tests for the standardized API error contract."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.exceptions import register_exception_handlers


def create_test_app() -> FastAPI:
    """Create a small application for error handler tests."""

    test_app = FastAPI()
    register_exception_handlers(test_app)

    @test_app.get("/validation")
    def validation_endpoint(value: int) -> dict[str, int]:
        return {"value": value}

    return test_app


def test_validation_error_uses_stable_code() -> None:
    """Validation failures use the validation_error code."""

    client = TestClient(create_test_app())

    response = client.get("/validation?value=not-an-integer")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert "fields" in response.json()["error"]["details"]


def test_validation_error_supports_spanish() -> None:
    """The Accept-Language header controls the error message language."""

    client = TestClient(create_test_app())

    response = client.get(
        "/validation?value=invalid",
        headers={"Accept-Language": "es-MX,es;q=0.9,en;q=0.8"},
    )

    assert response.status_code == 422
    assert response.headers["content-language"] == "es"
    assert response.json()["error"]["code"] == "validation_error"
    assert response.json()["error"]["message"] == (
        "La solicitud contiene datos no válidos."
    )


def test_validation_error_defaults_to_english() -> None:
    """Unsupported or missing language preferences default to English."""

    client = TestClient(create_test_app())

    response = client.get("/validation?value=invalid")

    assert response.status_code == 422
    assert response.headers["content-language"] == "en"
    assert response.json()["error"]["message"] == (
        "The request contains invalid data."
    )
