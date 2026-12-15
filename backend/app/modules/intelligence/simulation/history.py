"""User-scoped persistence for hypothetical simulation results."""

from __future__ import annotations

import hashlib
import json
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.modules.intelligence.storage.models import IntelligenceSimulationRun


async def persist_simulation(
    session: AsyncSession,
    user_id: UUID,
    *,
    request: dict[str, Any],
    result: dict[str, Any],
) -> None:
    simulation_id = UUID(str(result["simulation_id"]))
    request_json = json.dumps(request, sort_keys=True, separators=(",", ":"), default=str)
    key = hashlib.sha256(f"{simulation_id}:{request_json}".encode()).hexdigest()
    session.add(
        IntelligenceSimulationRun(
            id=simulation_id,
            user_id=user_id,
            simulation_name=str(result["name"]),
            status="HYPOTHETICAL",
            engine_version="finance-engine-v1",
            idempotency_key=key,
            request=request,
            result=result,
        )
    )
    await session.commit()


async def list_simulations(
    session: AsyncSession, user_id: UUID, *, limit: int, offset: int
) -> tuple[list[IntelligenceSimulationRun], int]:
    total = await session.scalar(
        select(func.count())
        .select_from(IntelligenceSimulationRun)
        .where(IntelligenceSimulationRun.user_id == user_id)
    )
    rows = await session.scalars(
        select(IntelligenceSimulationRun)
        .where(IntelligenceSimulationRun.user_id == user_id)
        .order_by(
            IntelligenceSimulationRun.created_at.desc(),
            IntelligenceSimulationRun.id,
        )
        .limit(limit)
        .offset(offset)
    )
    return list(rows), total or 0


async def get_simulation(
    session: AsyncSession, user_id: UUID, simulation_id: UUID
) -> IntelligenceSimulationRun:
    simulation = await session.scalar(
        select(IntelligenceSimulationRun).where(
            IntelligenceSimulationRun.id == simulation_id,
            IntelligenceSimulationRun.user_id == user_id,
        )
    )
    if simulation is None:
        raise NotFoundError("Simulation not found")
    return simulation


def simulation_view(simulation: IntelligenceSimulationRun) -> dict[str, Any]:
    return {
        "simulation_id": str(simulation.id),
        "name": simulation.simulation_name,
        "status": simulation.status,
        "engine_version": simulation.engine_version,
        "created_at": simulation.created_at.isoformat(),
        "request": simulation.request,
        "result": simulation.result,
    }
