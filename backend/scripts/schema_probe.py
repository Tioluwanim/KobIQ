"""Read-only verification of migrated table and migration state."""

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
    engine = create_async_engine(asyncpg_url(env.get("DATABASE_URL") or ""))
    try:
        async with engine.connect() as connection:
            revision = await connection.scalar(text("select version_num from alembic_version"))
            rows = await connection.execute(text("""
                select tablename
                from pg_tables
                where schemaname = 'public'
                order by tablename
            """))
            tables = [str(row[0]) for row in rows.all()]
            print(f"alembic_revision={revision}")
            print(f"table_count={len(tables)}")
            print("tables=" + ",".join(tables))
    except Exception as exc:
        print(f"schema_probe_failed={type(exc).__name__}")
        return 1
    finally:
        await engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
