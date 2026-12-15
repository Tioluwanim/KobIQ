import os

import pytest
from sqlalchemy.engine import make_url

from app.core.config import Environment, Settings

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL", "postgresql+asyncpg://kobiq:kobiq@localhost:5432/kobiq_test"
)
TEST_REDIS_URL = os.getenv("TEST_REDIS_URL", "redis://localhost:6379/15")
TEST_JWT_SECRET = "test-only-secret-0123456789-abcdefghij"

# Guard every test, not only the migration ones: these tests rewrite the database schema.
if not (make_url(TEST_DATABASE_URL).database or "").endswith("_test"):
    raise pytest.UsageError("Refusing to run: TEST_DATABASE_URL database name must end in '_test'")


def make_settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "environment": Environment.TEST,
        "database_url": TEST_DATABASE_URL,
        "redis_url": TEST_REDIS_URL,
        "jwt_secret": TEST_JWT_SECRET,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)  # type: ignore[arg-type]


@pytest.fixture
def settings() -> Settings:
    return make_settings()
