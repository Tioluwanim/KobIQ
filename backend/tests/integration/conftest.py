"""Integration tests run against a dedicated database whose name ends in `_test`."""

import asyncio
import os
import re
import subprocess
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from redis.asyncio import Redis
from sqlalchemy import NullPool, text
from sqlalchemy.ext.asyncio import create_async_engine

from app.infrastructure.database.revisions import PROJECT_ROOT
from app.main import create_app
from app.modules.notifications.email import Email
from tests.conftest import TEST_DATABASE_URL, TEST_JWT_SECRET, TEST_REDIS_URL, make_settings

Alembic = Callable[..., subprocess.CompletedProcess[str]]


def _alembic(*args: str) -> subprocess.CompletedProcess[str]:
    env = {
        **os.environ,
        "DATABASE_URL": TEST_DATABASE_URL,
        "REDIS_URL": TEST_REDIS_URL,
        "JWT_SECRET": TEST_JWT_SECRET,
        "ENVIRONMENT": "test",
    }
    return subprocess.run(  # noqa: S603 - fixed executable, test-controlled arguments
        [sys.executable, "-m", "alembic", *args],
        cwd=PROJECT_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )


@pytest.fixture
def alembic() -> Alembic:
    return _alembic


_TABLES = (
    "payment_events, payment_orders, durable_jobs, external_identities, "
    "opportunity_reports, opportunities, "
    "savings_contributions, savings_plans, "
    "financial_records, balance_snapshots, financial_preferences, "
    "audit_logs, one_time_tokens, refresh_tokens, auth_sessions, users"
)


@pytest.fixture(scope="session")
def migrated() -> None:
    _alembic("upgrade", "head")


class Outbox:
    def __init__(self) -> None:
        self.sent: list[Email] = []

    async def send(self, email: Email) -> None:
        self.sent.append(email)

    def token(self, to: str) -> str:
        """The token from the newest link sent to this address."""
        for email in reversed(self.sent):
            if email.to == to and (match := re.search(r"#token=([\w-]+)", email.body)):
                return match.group(1)
        raise AssertionError(f"no link was sent to {to}")


def sql(statement: str) -> list[Any]:
    """Run SQL directly, to set up or inspect state the API does not expose."""

    async def run() -> list[Any]:
        engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
        try:
            async with engine.begin() as connection:
                result = await connection.execute(text(statement))
                return list(result.all()) if result.returns_rows else []
        finally:
            await engine.dispose()

    return asyncio.run(run())


@pytest.fixture
def clean(migrated: None) -> None:
    sql("ALTER TABLE audit_logs DISABLE TRIGGER USER")
    sql(f"TRUNCATE {_TABLES}")
    sql("ALTER TABLE audit_logs ENABLE TRIGGER USER")
    client = Redis.from_url(TEST_REDIS_URL)

    async def flush() -> None:
        await client.flushdb()
        await client.aclose()

    asyncio.run(flush())


@dataclass
class Api:
    client: TestClient
    outbox: Outbox

    PASSWORD = "correct-horse-battery"

    def register(self, email: str = "ada@example.com", **overrides: str) -> Response:
        body = {
            "email": email,
            "password": self.PASSWORD,
            "first_name": "Ada",
            "last_name": "Obi",
            "phone_number": "08031234567",
            **overrides,
        }
        response: Response = self.client.post("/api/v1/auth/register", json=body)
        return response

    def login(self, email: str = "ada@example.com", password: str = PASSWORD) -> Response:
        body = {"email": email, "password": password}
        response: Response = self.client.post("/api/v1/auth/login", json=body)
        return response

    def signed_up(self, email: str = "ada@example.com", *, verify: bool = True) -> dict[str, str]:
        assert self.register(email).status_code == 202
        if verify:
            body = {"token": self.outbox.token(email), "password": self.PASSWORD}
            assert self.client.post("/api/v1/auth/verify-email", json=body).status_code == 204
        tokens: dict[str, str] = self.login(email).json()
        return tokens

    def staff(self, email: str, role: str) -> dict[str, str]:
        self.signed_up(email)
        sql(f"UPDATE users SET role = '{role}' WHERE email = '{email}'")  # noqa: S608
        tokens: dict[str, str] = self.login(email).json()
        return tokens


def bearer(tokens: dict[str, str]) -> dict[str, str]:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


@pytest.fixture
def api(clean: None) -> Iterator[Api]:
    app = create_app(make_settings())
    outbox = Outbox()
    app.state.email_sender = outbox
    with TestClient(app) as client:
        yield Api(client, outbox)
