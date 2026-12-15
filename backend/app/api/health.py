"""Liveness and readiness. Responses name the failing dependency but never the reason."""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Literal

from fastapi import APIRouter, Response
from pydantic import BaseModel
from sqlalchemy import text

from app.api.dependencies import EngineDep, RedisDep, SettingsDep
from app.infrastructure.database.revisions import code_heads

router = APIRouter(prefix="/health", tags=["health"])
logger = logging.getLogger(__name__)

CheckStatus = Literal["ok", "failed"]


class Liveness(BaseModel):
    status: Literal["ok"] = "ok"


class Readiness(BaseModel):
    status: Literal["ready", "not_ready"]
    checks: dict[str, CheckStatus]


async def _run(
    name: str, check: Callable[[], Awaitable[bool]], limit_seconds: float
) -> CheckStatus:
    try:
        async with asyncio.timeout(limit_seconds):
            return "ok" if await check() else "failed"
    except Exception as exc:
        logger.warning(
            "readiness check failed", extra={"check": name, "error_type": type(exc).__name__}
        )
        return "failed"


@router.get("/live")
async def live() -> Liveness:
    return Liveness()


@router.get("/ready", responses={503: {"model": Readiness}})
async def ready(
    response: Response, engine: EngineDep, redis: RedisDep, settings: SettingsDep
) -> Readiness:
    async def database() -> bool:
        async with engine.connect() as connection:
            return bool(await connection.scalar(text("SELECT 1")) == 1)

    async def migrations() -> bool:
        async with engine.connect() as connection:
            rows = await connection.execute(text("SELECT version_num FROM alembic_version"))
            return set(rows.scalars()) == code_heads()

    async def cache() -> bool:
        return bool(await redis.ping())

    timeout = settings.health_check_timeout_seconds
    names = ("database", "migrations", "redis")
    results = await asyncio.gather(
        *(
            _run(name, check, timeout)
            for name, check in zip(names, (database, migrations, cache), strict=True)
        )
    )
    checks = dict(zip(names, results, strict=True))
    is_ready = all(result == "ok" for result in results)
    if not is_ready:
        response.status_code = 503
    return Readiness(status="ready" if is_ready else "not_ready", checks=checks)
