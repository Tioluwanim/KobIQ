"""Attempt to create a dedicated PostgreSQL _test database for integration tests."""

import asyncio

from dotenv import dotenv_values
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine


def asyncpg_url(url: str) -> str:
    if url.startswith("postgresql://"):
        return "postgresql+asyncpg://" + url.removeprefix("postgresql://")
    return url


async def main() -> int:
    env = dotenv_values(".env")
    base_url = asyncpg_url(env.get("DATABASE_URL") or "")
    admin_url = base_url.rsplit("/", 1)[0] + "/postgres"
    engine = create_async_engine(admin_url, isolation_level="AUTOCOMMIT")
    try:
        async with engine.connect() as connection:
            exists = await connection.scalar(
                text("select datname from pg_database where datname='kobiq_test'")
            )
            if exists:
                print("test_database_exists=kobiq_test")
                return 0
            await connection.execute(text("create database kobiq_test"))
            print("test_database_created=kobiq_test")
    except Exception as exc:
        print(f"test_database_creation_failed={type(exc).__name__}")
        return 1
    finally:
        await engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
