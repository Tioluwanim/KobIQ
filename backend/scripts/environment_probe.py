"""Read-only connectivity checks for PostgreSQL, Redis and test database suitability."""

import asyncio

from dotenv import dotenv_values
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine


def asyncpg_url(url: str) -> str:
    if url.startswith("postgresql://"):
        return "postgresql+asyncpg://" + url.removeprefix("postgresql://")
    return url


async def main() -> int:
    env = dotenv_values(".env")
    database_url = env.get("DATABASE_URL") or ""
    redis_url = env.get("REDIS_URL") or ""
    status = 0

    if redis_url.lower().startswith("redis-cli"):
        marker = "redis://"
        position = redis_url.lower().find(marker)
        redis_url = redis_url[position:].strip().strip('"\'') if position >= 0 else ""

    if redis_url:
        redis = Redis.from_url(redis_url, socket_timeout=10)
        try:
            await redis.ping()
            print("Redis: OK")
        except Exception as exc:
            print(f"Redis: FAILED ({type(exc).__name__})")
            status = 1
        finally:
            await redis.aclose()

    if database_url:
        engine = create_async_engine(asyncpg_url(database_url), pool_pre_ping=True)
        try:
            async with engine.connect() as connection:
                database = await connection.scalar(text("select current_database()"))
                print("PostgreSQL login: OK")
                print(f"Current database name: {database}")
                print(f"Test database name valid: {str(database).endswith('_test')}")
        except Exception as exc:
            print(f"PostgreSQL login: FAILED ({type(exc).__name__})")
            status = 1
        finally:
            await engine.dispose()

        test_database_url = env.get("TEST_DATABASE_URL")
        if not test_database_url:
            test_database_url = asyncpg_url(database_url).rsplit("/", 1)[0] + "/postgres_test"
        test_engine = create_async_engine(test_database_url, pool_pre_ping=True)
        try:
            async with test_engine.connect() as connection:
                test_database = await connection.scalar(text("select current_database()"))
                print("PostgreSQL _test database: OK")
                print(f"Test database name: {test_database}")
        except Exception as exc:
            print(f"PostgreSQL _test database: NOT AVAILABLE ({type(exc).__name__})")
            status = 1
        finally:
            await test_engine.dispose()

    return status


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
