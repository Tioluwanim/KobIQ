import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.infrastructure.database.revisions import code_heads
from app.infrastructure.database.session import create_engine, create_session_factory
from app.main import create_app
from tests.conftest import make_settings
from tests.integration.conftest import Alembic

pytestmark = pytest.mark.integration


def test_migrations_upgrade_downgrade_and_match_models(alembic: Alembic) -> None:
    alembic("downgrade", "base")
    alembic("upgrade", "head")
    alembic("downgrade", "base")
    alembic("upgrade", "head")
    assert "No new upgrade operations detected" in alembic("check").stdout
    for head in code_heads():
        assert head in alembic("current").stdout


async def test_uncommitted_work_is_rolled_back() -> None:
    engine = create_engine(make_settings(database_pool_size=1, database_max_overflow=0))
    sessions = create_session_factory(engine)
    try:
        async with sessions() as session:
            await session.execute(text("CREATE TEMP TABLE scratch (n int)"))
        async with sessions() as session:
            assert await session.scalar(text("SELECT to_regclass('scratch')")) is None
    finally:
        await engine.dispose()


def test_ready_when_database_migrated_and_redis_up(alembic: Alembic) -> None:
    alembic("upgrade", "head")
    with TestClient(create_app(make_settings())) as client:
        response = client.get("/health/ready")
    assert response.status_code == 200, response.text
    assert response.json() == {
        "status": "ready",
        "checks": {"database": "ok", "migrations": "ok", "redis": "ok"},
    }


def test_not_ready_when_migrations_are_behind(alembic: Alembic) -> None:
    alembic("downgrade", "base")
    try:
        with TestClient(create_app(make_settings())) as client:
            response = client.get("/health/ready")
    finally:
        alembic("upgrade", "head")
    assert response.status_code == 503
    assert response.json()["checks"] == {"database": "ok", "migrations": "failed", "redis": "ok"}


@pytest.mark.parametrize(
    ("overrides", "failed"),
    [
        ({"redis_url": "redis://127.0.0.1:1/0"}, {"redis"}),
        (
            {"database_url": "postgresql+asyncpg://u:hunter2@127.0.0.1:1/x_test"},
            {"database", "migrations"},
        ),
    ],
)
def test_not_ready_when_a_dependency_is_down(
    alembic: Alembic, overrides: dict[str, object], failed: set[str]
) -> None:
    alembic("upgrade", "head")
    with TestClient(create_app(make_settings(**overrides))) as client:
        response = client.get("/health/ready")
    assert response.status_code == 503
    checks = response.json()["checks"]
    assert {name for name, result in checks.items() if result == "failed"} == failed
    assert "hunter2" not in response.text
