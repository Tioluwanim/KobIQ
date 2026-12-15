from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from app.core.exceptions import NotFoundError
from app.main import create_app
from tests.conftest import make_settings


class _Body(BaseModel):
    password: str = Field(min_length=12)


def _app() -> FastAPI:
    app = create_app(make_settings(cors_allowed_origins="https://kobiq.app"))

    @app.post("/_test/validate")
    async def validate(body: _Body) -> None: ...

    @app.get("/_test/missing")
    async def missing() -> None:
        raise NotFoundError("Savings plan not found")

    @app.get("/_test/crash")
    async def crash() -> None:
        raise RuntimeError("internal detail: db password is hunter2")

    return app


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(_app()) as test_client:
        yield test_client


def test_liveness_needs_no_dependencies() -> None:
    app = create_app(
        make_settings(
            database_url="postgresql+asyncpg://u:p@127.0.0.1:1/x_test",
            redis_url="redis://127.0.0.1:1/0",
        )
    )
    with TestClient(app) as client:
        assert client.get("/health/live").json() == {"status": "ok"}


def test_request_id_is_generated_and_safe_ids_are_reused(client: TestClient) -> None:
    assert len(client.get("/health/live").headers["X-Request-ID"]) == 32
    reused = client.get("/health/live", headers={"X-Request-ID": "trace-12345678"})
    assert reused.headers["X-Request-ID"] == "trace-12345678"


@pytest.mark.parametrize("bad", ["short", "x" * 65, "has spaces in it", 'quote"inject'])
def test_unsafe_request_ids_are_replaced(client: TestClient, bad: str) -> None:
    response = client.get("/health/live", headers={"X-Request-ID": bad})
    assert response.headers["X-Request-ID"] != bad


def test_security_headers(client: TestClient) -> None:
    headers = client.get("/health/live").headers
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["Cache-Control"] == "no-store"


def test_validation_errors_never_echo_input(client: TestClient) -> None:
    response = client.post("/_test/validate", json={"password": "hunter2"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert response.json()["error"]["details"][0]["field"] == "body.password"
    assert "hunter2" not in response.text


def test_app_and_framework_errors_share_one_envelope(client: TestClient) -> None:
    for path, status in (("/_test/missing", 404), ("/nope", 404)):
        response = client.get(path)
        assert response.status_code == status
        error = response.json()["error"]
        assert error["code"] == "not_found"
        assert error["request_id"] == response.headers["X-Request-ID"]
    assert client.delete("/health/live").json()["error"]["code"] == "method_not_allowed"


def test_unhandled_errors_are_opaque_and_traceable(client: TestClient) -> None:
    response = client.get("/_test/crash")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert response.json()["error"]["request_id"] == response.headers["X-Request-ID"]
    assert "hunter2" not in response.text


def test_browsers_can_read_crash_responses(client: TestClient) -> None:
    response = client.get("/_test/crash", headers={"Origin": "https://kobiq.app"})
    assert response.status_code == 500
    assert response.headers["access-control-allow-origin"] == "https://kobiq.app"
    assert "X-Request-ID" in response.headers["access-control-expose-headers"]


def test_cors_allows_only_listed_origins(client: TestClient) -> None:
    preflight = {"Access-Control-Request-Method": "GET"}
    allowed = client.options("/health/live", headers={"Origin": "https://kobiq.app", **preflight})
    denied = client.options("/health/live", headers={"Origin": "https://evil.example", **preflight})
    assert allowed.headers["access-control-allow-origin"] == "https://kobiq.app"
    assert "access-control-allow-origin" not in denied.headers


def test_docs_can_be_disabled() -> None:
    with TestClient(create_app(make_settings(docs_enabled=False))) as client:
        assert client.get("/docs").status_code == 404
        assert client.get("/openapi.json").status_code == 404
