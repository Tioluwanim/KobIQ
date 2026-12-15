"""Migrate the dedicated kobiq_test database with Alembic."""

import os
import subprocess
import sys

from dotenv import dotenv_values


def main() -> int:
    env = dotenv_values(".env")
    base_url = env.get("DATABASE_URL") or ""
    if base_url.startswith("postgresql://"):
        base_url = "postgresql+asyncpg://" + base_url.removeprefix("postgresql://")
    test_url = base_url.rsplit("/", 1)[0] + "/kobiq_test"

    child_env = dict(os.environ)
    child_env["TEST_DATABASE_URL"] = test_url
    child_env["DATABASE_URL"] = test_url
    child_env["ENVIRONMENT"] = "test"
    child_env["JWT_SECRET"] = "test-only-secret-0123456789-abcdefghij"  # noqa: S105

    result = subprocess.run(  # noqa: S603
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        env=child_env,
        check=False,
    )
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
