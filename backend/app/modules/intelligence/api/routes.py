"""Intelligence Engine API (v1 foundation).

These endpoints expose deterministic Twin/Guardian/Simulation capabilities.
They do not move money or mutate financial records.
"""

from datetime import date
from typing import Any, Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.api.dependencies import SessionDep
from app.core.exceptions import AppError
from app.modules.auth.dependencies import PrincipalDep
from app.modules.financial_profiles import service as profile_service
from app.modules.intelligence.guardian.service import assess_purchase
from app.modules.intelligence.simulation.service import run_simulation
from app.modules.intelligence.source_registry.registry import default_registry
from app.modules.intelligence.twin.state.model import build_twin_snapshot
from app.shared.money import Amount

router = APIRouter(prefix="/intelligence", tags=["intelligence"])


class GuardianRequest(BaseModel):
    amount: Amount
    purchase_date: date | None = None
    horizon_days: int = Field(default=30, ge=7, le=90)


class SimulationChange(BaseModel):
    type: Literal[
        "add_record",
        "remove_matching_records",
        "scale_category_spend",
        "one_off_expense",
        "one_off_income",
    ]
    kind: Literal["income", "expense", "commitment"] | None = None
    name: str | None = None
    category: str | None = None
    amount: Amount | None = None
    frequency: Literal["one_off", "daily", "weekly", "monthly", "yearly"] | None = None
    start_date: date | None = None
    end_date: date | None = None
    date_: date | None = Field(default=None, alias="date")
    factor: str | None = Field(
        default=None,
        description="Decimal factor for scale_category_spend, e.g. '0.9'",
    )
    estimated: bool = False


class SimulationRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    changes: list[SimulationChange] = Field(default_factory=list, max_length=20)
    horizon_days: int = Field(default=30, ge=7, le=90)
    purchase_amount: Amount | None = None
    purchase_date: date | None = None


@router.get("/sources")
async def list_sources(_: PrincipalDep) -> dict[str, Any]:
    """Source registry (configuration/availability metadata). No secrets."""
    reg = default_registry()
    return reg.as_dict()


@router.get("/twin")
async def get_twin(principal: PrincipalDep, session: SessionDep) -> dict[str, Any]:
    """Current Personal Financial Digital Twin snapshot (deterministic, read-only)."""
    return await build_twin_snapshot(session, principal.user.id)


@router.post("/guardian/assess")
async def guardian_assess(
    data: GuardianRequest, principal: PrincipalDep, session: SessionDep
) -> dict[str, Any]:
    today = profile_service.lagos_today()
    when = data.purchase_date or today
    if when < today:
        raise AppError("purchase_date cannot be in the past")
    if when > today.replace(year=today.year + 1):
        raise AppError("purchase_date must be within one year")
    return await assess_purchase(
        session,
        user_id=principal.user.id,
        amount=data.amount,
        purchase_date=when,
        horizon_days=data.horizon_days,
    )


@router.post("/simulation/run")
async def simulation_run(
    data: SimulationRequest, principal: PrincipalDep, session: SessionDep
) -> dict[str, Any]:
    today = profile_service.lagos_today()
    if data.purchase_date and data.purchase_date < today:
        raise AppError("purchase_date cannot be in the past")
    # validate change payload minimal requirements
    for i, c in enumerate(data.changes):
        if c.type in {"add_record", "one_off_expense", "one_off_income"} and c.amount is None:
            raise AppError(f"changes[{i}].amount is required for {c.type}")
        if c.type == "add_record" and (c.kind is None or c.frequency is None):
            raise AppError(f"changes[{i}].kind and frequency are required for add_record")
        if c.type == "scale_category_spend" and not c.category:
            raise AppError(f"changes[{i}].category is required for scale_category_spend")
        if c.type == "scale_category_spend" and c.factor is None:
            raise AppError(f"changes[{i}].factor is required for scale_category_spend")
    return await run_simulation(
        session,
        user_id=principal.user.id,
        name=data.name,
        changes=[c.model_dump(by_alias=True, exclude_none=True) for c in data.changes],
        horizon_days=data.horizon_days,
        purchase_amount=data.purchase_amount,
        purchase_date=data.purchase_date,
    )


@router.get("/health")
async def intelligence_health(principal: PrincipalDep, session: SessionDep) -> dict[str, Any]:
    """Lightweight status for the intelligence foundation (no external calls)."""
    snap = await build_twin_snapshot(session, principal.user.id)
    reg = default_registry()
    return {
        "status": "ok",
        "model_version": snap["model_version"],
        "engine_version": snap["engine_version"],
        "has_data": snap["data_quality"]["has_any_data"],
        "sources_configured": len(reg.list()),
        "sources_enabled": len(reg.list(enabled_only=True)),
        "external_connectors_configured": False,
        "notes": [
            "Deterministic Twin/Guardian/Simulation foundation active.",
            "Bank/news/community/web connectors are registered but not configured.",
        ],
    }
