"""Read-only database role and test-database privilege probe."""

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
    url = asyncpg_url(env.get("DATABASE_URL") or "")
    engine = create_async_engine(url)
    try:
        async with engine.connect() as connection:
            database = await connection.scalar(text("select current_database()"))
            row = await connection.execute(
                text(
                    "select rolsuper, rolcreatedb, rolcreaterole "
                    "from pg_roles where rolname=current_user"
                )
            )
            privileges = row.first()
            print(f"current_database={database}")
            print(f"role_createdb={bool(privileges and privileges.rolcreatedb)}")
            print(f"role_super={bool(privileges and privileges.rolsuper)}")
    except Exception as exc:
        print(f"database_probe_failed={type(exc).__name__}")
        return 1
    finally:
        await engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
