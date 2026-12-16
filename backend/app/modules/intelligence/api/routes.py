"""Intelligence Engine API (v1 foundation).

These endpoints expose deterministic Twin/Guardian/Simulation capabilities.
They do not move money or mutate financial records.
"""

import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Query, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import SessionDep, SettingsDep
from app.core.exceptions import AppError, NotFoundError
from app.modules.auth.dependencies import PrincipalDep
from app.modules.bank_connections.models import BankConnection
from app.modules.financial_profiles import service as profile_service
from app.modules.intelligence.guardian import events as guardian_events
from app.modules.intelligence.guardian.service import assess_purchase
from app.modules.intelligence.inference.llm import GroqChatService, LLMUnavailable
from app.modules.intelligence.simulation import history as simulation_history
from app.modules.intelligence.simulation.service import run_simulation
from app.modules.intelligence.source_registry.registry import default_registry
from app.modules.intelligence.storage.models import (
    CopilotConversation,
    CopilotMessage,
)
from app.modules.intelligence.twin.forecasting.service import forecast_platform_payments
from app.modules.intelligence.twin.snapshots.service import (
    enqueue_refresh,
    get_refresh_job,
    job_status,
    list_snapshots,
    persist_snapshot,
)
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
        max_length=32,
        description="Decimal factor for scale_category_spend, e.g. '0.9'",
    )
    estimated: bool = False

    @field_validator("factor")
    @classmethod
    def valid_scale_factor(cls, value: str | None) -> str | None:
        if value is None:
            return value
        try:
            factor = Decimal(value)
        except InvalidOperation as exc:
            raise ValueError("factor must be a finite decimal from 0 through 10") from exc
        if not factor.is_finite() or not Decimal("0") <= factor <= Decimal("10"):
            raise ValueError("factor must be a finite decimal from 0 through 10")
        return value

    @model_validator(mode="after")
    def valid_record_dates(self) -> "SimulationChange":
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.end_date < self.start_date
        ):
            raise ValueError("end_date cannot be before start_date")
        if (self.start_date is not None or self.end_date is not None) and (
            self.type != "add_record"
        ):
            raise ValueError("start_date and end_date are only valid for add_record")
        if self.factor is not None and self.type != "scale_category_spend":
            raise ValueError("factor is only valid for scale_category_spend")
        if self.type == "scale_category_spend" and self.factor is None:
            raise ValueError("factor is required for scale_category_spend")
        if self.date_ is not None and self.type not in {
            "one_off_expense",
            "one_off_income",
        }:
            raise ValueError("date is only valid for one-off scenarios")
        if (self.kind is not None or self.frequency is not None) and (self.type != "add_record"):
            raise ValueError("kind and frequency are only valid for add_record")
        return self


class SimulationRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    changes: list[SimulationChange] = Field(default_factory=list, max_length=20)
    horizon_days: int = Field(default=30, ge=7, le=90)
    purchase_amount: Amount | None = None
    purchase_date: date | None = None


class SnapshotHistoryItem(BaseModel):
    id: UUID
    snapshot_version: int
    feature_version: str
    model_version: str
    engine_version: str
    as_of: datetime
    created_at: datetime
    data_quality: dict[str, Any]
    snapshot: dict[str, Any]


class SnapshotHistoryResponse(BaseModel):
    items: list[SnapshotHistoryItem]
    total: int
    limit: int
    offset: int


class RefreshJobResponse(BaseModel):
    job_id: UUID
    status: str
    attempts: int
    created_at: datetime
    updated_at: datetime
    available_at: datetime
    error: str | None
    result: dict[str, Any] | None = None


class ForecastPrediction(BaseModel):
    period: str
    predicted_value: str | None
    lower_bound: str | None
    upper_bound: str | None
    status: str


class ForecastResponse(BaseModel):
    series_kind: str
    currency: str
    forecast_horizon_months: int
    generated_at: datetime
    source_period: dict[str, Any]
    data_freshness: dict[str, Any]
    model_id: str | None
    model_version: str | None
    baseline_model: str
    predictions: list[ForecastPrediction]
    evaluation: dict[str, Any]
    uncertainty: str
    missing_information: list[str]
    assumptions: list[str]


class GuardianHistoryItem(BaseModel):
    id: UUID
    assessment_type: str
    classification: str
    assessed_at: datetime
    acknowledged_at: datetime | None
    resolved_at: datetime | None
    result: dict[str, Any]


class GuardianHistoryResponse(BaseModel):
    items: list[GuardianHistoryItem]
    total: int
    limit: int
    offset: int


class EventAssessmentResponse(BaseModel):
    assessment_id: str
    assessment_type: str
    classification: str
    confidence: str
    event_id: str
    assessed_at: datetime
    source: dict[str, Any]
    baseline: dict[str, Any]
    evidence: list[dict[str, Any]]
    explanation: str
    suggested_next_step: str
    rules_version: str
    limitations: list[str]
    freshness: dict[str, Any] | None = None


class SimulationHistoryItem(BaseModel):
    simulation_id: UUID
    name: str
    status: str
    engine_version: str
    created_at: datetime
    request: dict[str, Any]
    result: dict[str, Any]


class SimulationHistoryResponse(BaseModel):
    items: list[SimulationHistoryItem]
    total: int
    limit: int
    offset: int


@router.get("/sources")
async def list_sources(
    principal: PrincipalDep, session: SessionDep, settings: SettingsDep
) -> dict[str, Any]:
    """Source registry with provider and current-user availability, never credentials."""
    reg = default_registry()
    result = reg.as_dict()
    connections = list(
        await session.scalars(
            select(BankConnection).where(BankConnection.user_id == principal.user.id)
        )
    )
    active = [
        connection
        for connection in connections
        if connection.status == "CONNECTED" and connection.consent_status == "GRANTED"
    ]
    bank_source = next(
        (source for source in result["sources"] if source["source_id"] == "bank.transactions"),
        None,
    )
    if bank_source is not None:
        bank_source["enabled"] = bool(active)
        bank_source["user_available"] = bool(active)
        bank_source["metadata"].update(
            {
                "provider_configured": bool(
                    settings.mono_enabled and settings.mono_public_key and settings.mono_secret_key
                ),
                "active_connection_count": len(active),
                "last_synced_at": max(
                    (connection.last_sync_at for connection in active if connection.last_sync_at),
                    default=None,
                ),
                "operational_status": (
                    "connected_consent_granted"
                    if active
                    else "awaiting_user_connection"
                    if settings.mono_enabled
                    else "provider_not_configured"
                ),
            }
        )
        if bank_source["metadata"]["last_synced_at"] is not None:
            bank_source["metadata"]["last_synced_at"] = bank_source["metadata"][
                "last_synced_at"
            ].isoformat()
    return result


@router.get("/twin/history", response_model=SnapshotHistoryResponse)
async def get_twin_history(
    principal: PrincipalDep,
    session: SessionDep,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> SnapshotHistoryResponse:
    rows, total = await list_snapshots(session, principal.user.id, limit=limit, offset=offset)
    return SnapshotHistoryResponse(
        items=[
            SnapshotHistoryItem(
                id=row.id,
                snapshot_version=row.snapshot_version,
                feature_version=row.feature_version,
                model_version=row.model_version,
                engine_version=row.engine_version,
                as_of=row.as_of,
                created_at=row.created_at,
                data_quality=row.data_quality,
                snapshot=row.snapshot,
            )
            for row in rows
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/twin/refresh",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=RefreshJobResponse,
)
async def request_twin_refresh(principal: PrincipalDep, session: SessionDep) -> dict[str, Any]:
    job = await enqueue_refresh(session, principal.user.id)
    return job_status(job)


@router.get("/twin/refresh/{job_id}", response_model=RefreshJobResponse)
async def get_twin_refresh_status(
    job_id: UUID, principal: PrincipalDep, session: SessionDep
) -> dict[str, Any]:
    job = await get_refresh_job(session, principal.user.id, job_id)
    if job is None:
        raise NotFoundError("Twin refresh job not found")
    return job_status(job)


@router.get("/twin")
async def get_twin(principal: PrincipalDep, session: SessionDep) -> dict[str, Any]:
    """Current Personal Financial Digital Twin snapshot (deterministic, read-only)."""
    snapshot = await build_twin_snapshot(session, principal.user.id)
    await persist_snapshot(session, principal.user.id, snapshot)
    await session.commit()
    return snapshot


@router.get("/twin/forecast", response_model=ForecastResponse)
async def get_twin_forecast(
    principal: PrincipalDep,
    session: SessionDep,
    horizon_months: int = Query(default=3, ge=1, le=12),
) -> dict[str, Any]:
    """Forecast confirmed KobIQ payment outflows only; not total personal spending."""
    return await forecast_platform_payments(
        session, principal.user.id, horizon_months=horizon_months
    )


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
    result = await assess_purchase(
        session,
        user_id=principal.user.id,
        amount=data.amount,
        purchase_date=when,
        horizon_days=data.horizon_days,
    )
    await guardian_events.record_purchase_assessment(session, principal.user.id, result)
    return result


@router.get("/guardian/assessments", response_model=GuardianHistoryResponse)
async def get_guardian_assessments(
    principal: PrincipalDep,
    session: SessionDep,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> GuardianHistoryResponse:
    rows, total = await guardian_events.list_assessments(
        session, principal.user.id, limit=limit, offset=offset
    )
    return GuardianHistoryResponse(
        items=[GuardianHistoryItem(**guardian_events.assessment_view(row)) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/guardian/assessments/{assessment_id}")
async def get_guardian_assessment(
    assessment_id: UUID, principal: PrincipalDep, session: SessionDep
) -> GuardianHistoryItem:
    assessment = await guardian_events.get_assessment(session, principal.user.id, assessment_id)
    return GuardianHistoryItem(**guardian_events.assessment_view(assessment))


@router.post(
    "/guardian/events/{event_id}/assess",
    response_model=EventAssessmentResponse,
)
async def assess_financial_event(
    event_id: UUID, principal: PrincipalDep, session: SessionDep
) -> dict[str, Any]:
    return await guardian_events.assess_event(session, principal.user.id, event_id)


@router.post("/guardian/assessments/{assessment_id}/acknowledge")
async def acknowledge_guardian_assessment(
    assessment_id: UUID, principal: PrincipalDep, session: SessionDep
) -> GuardianHistoryItem:
    assessment = await guardian_events.mark_assessment(
        session, principal.user.id, assessment_id, resolve=False
    )
    return GuardianHistoryItem(**guardian_events.assessment_view(assessment))


@router.post("/guardian/assessments/{assessment_id}/resolve")
async def resolve_guardian_assessment(
    assessment_id: UUID, principal: PrincipalDep, session: SessionDep
) -> GuardianHistoryItem:
    assessment = await guardian_events.mark_assessment(
        session, principal.user.id, assessment_id, resolve=True
    )
    return GuardianHistoryItem(**guardian_events.assessment_view(assessment))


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
    changes = [c.model_dump(mode="json", by_alias=True, exclude_none=True) for c in data.changes]
    result = await run_simulation(
        session,
        user_id=principal.user.id,
        name=data.name,
        changes=changes,
        horizon_days=data.horizon_days,
        purchase_amount=data.purchase_amount,
        purchase_date=data.purchase_date,
    )
    await simulation_history.persist_simulation(
        session,
        principal.user.id,
        request=data.model_dump(mode="json", by_alias=True, exclude_none=True),
        result=result,
    )
    return result


@router.get("/simulations", response_model=SimulationHistoryResponse)
async def get_simulation_history(
    principal: PrincipalDep,
    session: SessionDep,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> SimulationHistoryResponse:
    rows, total = await simulation_history.list_simulations(
        session, principal.user.id, limit=limit, offset=offset
    )
    return SimulationHistoryResponse(
        items=[SimulationHistoryItem(**simulation_history.simulation_view(row)) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/simulations/{simulation_id}")
async def get_simulation_details(
    simulation_id: UUID, principal: PrincipalDep, session: SessionDep
) -> SimulationHistoryItem:
    simulation = await simulation_history.get_simulation(session, principal.user.id, simulation_id)
    return SimulationHistoryItem(**simulation_history.simulation_view(simulation))


class CopilotRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: UUID | None = None
    stream: bool = False


class CopilotMessageView(BaseModel):
    id: UUID
    role: str
    content: str
    model: str | None
    provider: str
    usage: dict[str, Any]
    created_at: datetime


class CopilotConversationView(BaseModel):
    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime
    messages: list[CopilotMessageView] = []


async def _copilot_context(session: SessionDep, user_id: UUID) -> str:
    twin = await build_twin_snapshot(session, user_id)
    quality = twin["data_quality"]
    return (
        "You are KobIQ Copilot. Explain only the supplied deterministic financial context. "
        "Never promise, authorize, move, or verify money. "
        f"Currency: NGN. Data quality: {quality}. "
        f"Twin provenance: {twin['provenance']}."
    )


async def _get_conversation(
    session: AsyncSession,
    user_id: UUID,
    conversation_id: UUID | None,
) -> CopilotConversation:
    if conversation_id is not None:
        conversation = await session.scalar(
            select(CopilotConversation).where(
                CopilotConversation.id == conversation_id,
                CopilotConversation.user_id == user_id,
            )
        )
        if conversation is None:
            raise NotFoundError("Copilot conversation not found")
        return conversation
    conversation = CopilotConversation(user_id=user_id, title="KobIQ financial conversation")
    session.add(conversation)
    await session.flush()
    return conversation


@router.post("/copilot/chat")
async def copilot_chat(
    data: CopilotRequest,
    principal: PrincipalDep,
    session: SessionDep,
    settings: SettingsDep,
) -> dict[str, Any]:
    conversation = await _get_conversation(session, principal.user.id, data.conversation_id)
    system_context = await _copilot_context(session, principal.user.id)
    previous = list(
        await session.scalars(
            select(CopilotMessage)
            .where(CopilotMessage.conversation_id == conversation.id)
            .order_by(CopilotMessage.created_at.desc())
            .limit(10)
        )
    )
    previous.reverse()
    messages = [{"role": "system", "content": system_context}]
    messages.extend(
        {"role": message.role, "content": message.content}
        for message in previous
        if message.role in {"user", "assistant"}
    )
    messages.append({"role": "user", "content": data.message})

    session.add(
        CopilotMessage(
            conversation_id=conversation.id,
            role="user",
            content=data.message,
            provider="groq",
            usage_json={},
        )
    )
    await session.flush()

    service = GroqChatService(settings)
    try:
        body = await service.chat(messages)
        choice = (body.get("choices") or [{}])[0]
        content = ((choice.get("message") or {}).get("content") or "").strip()
        if not content:
            raise LLMUnavailable("Groq returned no answer")
    except LLMUnavailable:
        content = (
            "AI explanation is temporarily unavailable. The deterministic KobIQ figures "
            "and their source information remain available in the Twin and Guardian views."
        )
        body = {}
    usage = body.get("usage") if isinstance(body.get("usage"), dict) else {}
    session.add(
        CopilotMessage(
            conversation_id=conversation.id,
            role="assistant",
            content=content,
            model=settings.groq_model,
            provider="groq",
            usage_json=usage,
        )
    )
    await session.commit()
    return {
        "conversation_id": str(conversation.id),
        "message": content,
        "model": settings.groq_model,
        "provider": "groq",
        "usage": usage,
        "fallback": isinstance(body, dict) and not body,
    }


@router.post("/copilot/chat/stream")
async def copilot_chat_stream(
    data: CopilotRequest,
    principal: PrincipalDep,
    session: SessionDep,
    settings: SettingsDep,
):
    conversation = await _get_conversation(session, principal.user.id, data.conversation_id)
    system_context = await _copilot_context(session, principal.user.id)
    previous = list(
        await session.scalars(
            select(CopilotMessage)
            .where(CopilotMessage.conversation_id == conversation.id)
            .order_by(CopilotMessage.created_at.desc())
            .limit(10)
        )
    )
    previous.reverse()
    messages = [{"role": "system", "content": system_context}]
    messages.extend(
        {"role": message.role, "content": message.content}
        for message in previous
        if message.role in {"user", "assistant"}
    )
    messages.append({"role": "user", "content": data.message})
    session.add(
        CopilotMessage(
            conversation_id=conversation.id,
            role="user",
            content=data.message,
            provider="groq",
            usage_json={},
        )
    )
    await session.commit()
    service = GroqChatService(settings)

    async def events():
        yield f"data: {{\"conversation_id\":\"{conversation.id}\"}}\n\n"
        answer_parts: list[str] = []
        try:
            async for chunk in service.stream(messages):
                answer_parts.append(chunk)
                yield f"data: {json.dumps({'delta': chunk})}\n\n"
        except LLMUnavailable:
            answer = (
                "AI explanation is temporarily unavailable. Deterministic KobIQ figures "
                "remain available in the Twin and Guardian views."
            )
            answer_parts = [answer]
            yield f"data: {json.dumps({'delta': answer})}\n\n"
        if answer_parts:
            session.add(
                CopilotMessage(
                    conversation_id=conversation.id,
                    role="assistant",
                    content="".join(answer_parts),
                    model=settings.groq_model,
                    provider="groq",
                    usage_json={},
                )
            )
            await session.commit()
        yield "data: [DONE]\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")


@router.get("/copilot/conversations")
async def list_copilot_conversations(
    principal: PrincipalDep,
    session: SessionDep,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    total = await session.scalar(
        select(func.count())
        .select_from(CopilotConversation)
        .where(CopilotConversation.user_id == principal.user.id)
    )
    conversations = list(
        await session.scalars(
            select(CopilotConversation)
            .where(CopilotConversation.user_id == principal.user.id)
            .order_by(CopilotConversation.updated_at.desc())
            .limit(limit)
            .offset(offset)
        )
    )
    items: list[dict[str, Any]] = []
    for conversation in conversations:
        messages = list(
            await session.scalars(
                select(CopilotMessage)
                .where(CopilotMessage.conversation_id == conversation.id)
                .order_by(CopilotMessage.created_at.asc())
            )
        )
        items.append(
            {
                "id": str(conversation.id),
                "title": conversation.title,
                "created_at": conversation.created_at,
                "updated_at": conversation.updated_at,
                "messages": [
                    {
                        "id": str(message.id),
                        "role": message.role,
                        "content": message.content,
                        "model": message.model,
                        "provider": message.provider,
                        "usage": message.usage_json,
                        "created_at": message.created_at,
                    }
                    for message in messages
                ],
            }
        )
    return {"items": items, "total": total or 0, "limit": limit, "offset": offset}


@router.get("/health")
async def intelligence_health(principal: PrincipalDep, session: SessionDep) -> dict[str, Any]:
    """Lightweight status for the intelligence foundation (no external calls)."""
    snap = await build_twin_snapshot(session, principal.user.id)
    reg = default_registry()
    has_consented_bank = (
        await session.scalar(
            select(BankConnection.id)
            .where(
                BankConnection.user_id == principal.user.id,
                BankConnection.status == "CONNECTED",
                BankConnection.consent_status == "GRANTED",
            )
            .limit(1)
        )
        is not None
    )
    enabled_sources = [
        source
        for source in reg.list(enabled_only=True)
        if source.source_id != "bank.transactions" or has_consented_bank
    ]
    return {
        "status": "ok",
        "model_version": snap["model_version"],
        "engine_version": snap["engine_version"],
        "has_data": snap["data_quality"]["has_any_data"],
        "sources_configured": len(reg.list()),
        "sources_enabled": len(enabled_sources),
        "external_connectors_configured": False,
        "notes": [
            "Deterministic financial arithmetic remains the authority for affordability.",
            "Bank context is consent-gated and excluded from financial totals and forecasts.",
            "News/community/web connectors and model providers are not configured.",
            "Internal event indexing and persisted snapshots require migration 0010.",
        ],
    }
