"""Run pytest integration tests against kobiq_test and the configured Redis."""

import os
import subprocess
import sys

from dotenv import dotenv_values


def main() -> int:
    env = dotenv_values(".env")
    database_url = env.get("DATABASE_URL") or ""
    if database_url.startswith("postgresql://"):
        database_url = "postgresql+asyncpg://" + database_url.removeprefix("postgresql://")
    test_database_url = database_url.rsplit("/", 1)[0] + "/kobiq_test"

    redis_url = env.get("REDIS_URL") or ""
    if redis_url.lower().startswith("redis-cli"):
        marker = "redis://"
        position = redis_url.lower().find(marker)
        redis_url = redis_url[position:].strip().strip('"\'') if position >= 0 else ""

    child_env = dict(os.environ)
    child_env["TEST_DATABASE_URL"] = test_database_url
    child_env["TEST_REDIS_URL"] = redis_url
    child_env["ENVIRONMENT"] = "test"
    child_env["JWT_SECRET"] = "test-only-secret-0123456789-abcdefghij"  # noqa: S105

    args = sys.argv[1:] or ["tests/integration", "-q"]
    result = subprocess.run(  # noqa: S603 - fixed Python executable and pytest arguments
        [sys.executable, "-m", "pytest", *args],
        env=child_env,
        check=False,
    )
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
