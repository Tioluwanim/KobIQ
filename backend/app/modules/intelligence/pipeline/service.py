"""Idempotent ingestion of internal source records into the intelligence event index."""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.financial_profiles import service as profile_service
from app.modules.financial_profiles.models import FinancialRecord
from app.modules.intelligence.normalization.financial_records import FinancialEvent
from app.modules.intelligence.storage.models import (
    IntelligenceFinancialEvent,
    IntelligencePipelineRun,
    IntelligenceRawEvent,
)
from app.modules.payments.models import PaymentOrder
from app.modules.savings.models import SavingsContribution

logger = logging.getLogger(__name__)
SCHEMA_VERSION = "1.0"


def _hash(value: object) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _idempotency_key(source_id: str, source_record_id: UUID) -> str:
    return _hash(f"{source_id}:{source_record_id}")


def _profile_event(row: FinancialRecord) -> FinancialEvent:
    verification = profile_service.effective_status(row)
    if row.kind == "income":
        event_type = "INCOME"
        direction = "INFLOW"
    elif row.kind == "commitment":
        event_type = "COMMITMENT"
        direction = None
    elif row.frequency != "one_off":
        event_type = "RECURRING_EXPENSE"
        direction = "OUTFLOW"
    else:
        event_type = "EXPENSE"
        direction = "OUTFLOW"
    confidence = {
        "NOVAC_VERIFIED": "HIGH",
        "USER_REPORTED": "MODERATE",
        "ESTIMATED": "LOW",
        "NEEDS_UPDATE": "LOW",
    }[verification]
    return FinancialEvent(
        user_id=row.user_id,
        source_id="user.financial_records",
        source_kind="USER",
        source_record_id=str(row.id),
        event_type=event_type,
        direction=direction,
        amount=row.amount,
        currency=row.currency,
        description=row.name,
        category=row.category,
        status="PROFILE_ASSERTION",
        occurred_at=None,
        recorded_at=row.confirmed_at,
        verification_status=verification,
        confidence=confidence,
        idempotency_key=_idempotency_key("user.financial_records", row.id),
        schema_version=SCHEMA_VERSION,
        provenance={
            "source_module": "financial_profiles",
            "source_record_id": str(row.id),
            "record_semantics": "profile_assertion_not_transaction",
            "frequency": row.frequency,
            "effective_from": row.start_date.isoformat(),
            "effective_until": row.end_date.isoformat() if row.end_date else None,
            "original_source": row.source,
        },
    )


def _payment_event(row: PaymentOrder) -> FinancialEvent:
    occurred_at = row.completed_at or row.updated_at
    if occurred_at.tzinfo is None:
        occurred_at = occurred_at.replace(tzinfo=UTC)
    succeeded = row.status == "SUCCEEDED"
    reversed_payment = row.status == "REVERSED"
    refunded_payment = row.status == "REFUNDED"
    amount = None if reversed_payment or refunded_payment else row.amount
    return FinancialEvent(
        user_id=row.user_id,
        source_id="platform.payments",
        source_kind="PLATFORM",
        source_record_id=str(row.id),
        event_type="REVERSAL" if reversed_payment else "REFUND" if refunded_payment else "PAYMENT",
        direction="OUTFLOW" if succeeded else None,
        amount=amount,
        currency=row.currency,
        description=row.description,
        category=row.order_type,
        status=row.status,
        occurred_at=occurred_at,
        recorded_at=row.updated_at,
        verification_status=(
            "PLATFORM_CONFIRMED"
            if row.status in {"SUCCEEDED", "REVERSED", "REFUNDED", "FAILED"}
            else "PLATFORM_REPORTED"
        ),
        confidence="HIGH" if row.status in {"SUCCEEDED", "REVERSED", "FAILED"} else "UNKNOWN",
        idempotency_key=_idempotency_key("platform.payments", row.id),
        schema_version=SCHEMA_VERSION,
        provenance={
            "source_module": "payments",
            "source_record_id": str(row.id),
            "provider": row.provider_name,
            "provider_reference": row.provider_reference,
            "semantics": "platform_payment_order_not_reconciled_bank_transaction",
        },
    )


def _contribution_event(row: SavingsContribution) -> FinancialEvent:
    confirmed = row.evidence == "PAYMENT_CONFIRMED" and row.voided_at is None
    occurred_at = datetime.combine(
        row.contributed_on,
        datetime.min.time(),
        tzinfo=profile_service.LAGOS,
    ).astimezone(UTC)
    return FinancialEvent(
        user_id=row.user_id,
        source_id="platform.savings",
        source_kind="PLATFORM",
        source_record_id=str(row.id),
        event_type="SAVINGS_CONTRIBUTION",
        direction=None,
        amount=row.amount,
        currency="NGN",
        description=None,
        category="savings",
        status=(
            "VOIDED"
            if row.voided_at is not None
            else "PAYMENT_CONFIRMED"
            if confirmed
            else "USER_REPORTED"
        ),
        occurred_at=occurred_at,
        recorded_at=row.created_at,
        verification_status="PAYMENT_CONFIRMED" if confirmed else "USER_REPORTED",
        confidence="LOW" if row.voided_at else "HIGH" if confirmed else "MODERATE",
        idempotency_key=_idempotency_key("platform.savings", row.id),
        schema_version=SCHEMA_VERSION,
        provenance={
            "source_module": "savings",
            "source_record_id": str(row.id),
            "plan_id": str(row.plan_id),
            "payment_reference": row.payment_reference,
            "evidence": row.evidence,
            "voided_at": row.voided_at.isoformat() if row.voided_at else None,
            "semantics": "goal_progress_not_general_spending",
        },
    )


async def collect_internal_events(session: AsyncSession, user_id: UUID) -> list[FinancialEvent]:
    records = await session.scalars(
        select(FinancialRecord).where(FinancialRecord.user_id == user_id)
    )
    payments = await session.scalars(select(PaymentOrder).where(PaymentOrder.user_id == user_id))
    contributions = await session.scalars(
        select(SavingsContribution).where(
            SavingsContribution.user_id == user_id,
        )
    )
    events = [_profile_event(row) for row in records]
    events.extend(_payment_event(row) for row in payments)
    events.extend(_contribution_event(row) for row in contributions)
    return events


async def _remove_deleted_source_records(
    session: AsyncSession, user_id: UUID, events: list[FinancialEvent]
) -> int:
    source_ids = {
        "user.financial_records",
        "platform.payments",
        "platform.savings",
    }
    active_records = {
        (event.source_id, event.source_record_id)
        for event in events
        if event.source_record_id is not None
    }
    stored_events = await session.scalars(
        select(IntelligenceFinancialEvent).where(
            IntelligenceFinancialEvent.user_id == user_id,
            IntelligenceFinancialEvent.source_id.in_(source_ids),
        )
    )
    stale_events = [
        event
        for event in stored_events
        if (event.source_id, event.source_record_id) not in active_records
    ]
    for event in stale_events:
        await session.delete(event)

    raw_events = await session.scalars(
        select(IntelligenceRawEvent).where(
            IntelligenceRawEvent.user_id == user_id,
            IntelligenceRawEvent.source_id.in_(source_ids),
        )
    )
    stale_raw = [
        raw_event
        for raw_event in raw_events
        if raw_event.source_record_id is not None
        and (raw_event.source_id, raw_event.source_record_id) not in active_records
    ]
    for raw_event in stale_raw:
        await session.delete(raw_event)
    return len(stale_events)


def _event_payload(event: FinancialEvent) -> dict[str, Any]:
    return event.model_dump(mode="json", exclude={"id"})


async def _upsert_event(session: AsyncSession, user_id: UUID, event: FinancialEvent) -> None:
    payload = _event_payload(event)
    payload_hash = _hash(payload)
    capture_key = _hash(f"{event.source_id}:{event.source_record_id}:{payload_hash}")
    raw_values: dict[str, Any] = {
        "user_id": user_id,
        "source_id": event.source_id,
        "source_kind": event.source_kind,
        "source_record_id": event.source_record_id,
        "occurred_at": event.occurred_at,
        "schema_version": event.schema_version,
        "payload_hash": payload_hash,
        "capture_key": capture_key,
        "verification_metadata": {
            "verification_status": event.verification_status,
            "confidence": event.confidence,
        },
        "retention_mode": "source_reference_only",
    }
    raw_insert = (
        insert(IntelligenceRawEvent)
        .values(**raw_values)
        .on_conflict_do_nothing(index_elements=["user_id", "source_id", "capture_key"])
        .returning(IntelligenceRawEvent.id)
    )
    raw_id = await session.scalar(raw_insert)
    if raw_id is None:
        raw_id = await session.scalar(
            select(IntelligenceRawEvent.id).where(
                IntelligenceRawEvent.user_id == user_id,
                IntelligenceRawEvent.source_id == event.source_id,
                IntelligenceRawEvent.capture_key == capture_key,
            )
        )
    if raw_id is None:
        raise RuntimeError("Raw intelligence event could not be resolved after upsert")

    values: dict[str, Any] = {
        "user_id": user_id,
        "raw_event_id": raw_id,
        "source_id": event.source_id,
        "source_kind": event.source_kind,
        "source_record_id": event.source_record_id,
        "event_type": event.event_type,
        "direction": event.direction,
        "amount": event.amount,
        "currency": event.currency,
        "description": event.description,
        "category": event.category,
        "status": event.status,
        "occurred_at": event.occurred_at,
        "recorded_at": event.recorded_at,
        "verification_status": event.verification_status,
        "confidence": event.confidence,
        "idempotency_key": event.idempotency_key,
        "schema_version": event.schema_version,
        "provenance": event.provenance,
    }
    upsert = insert(IntelligenceFinancialEvent).values(**values)
    await session.execute(
        upsert.on_conflict_do_update(
            index_elements=["user_id", "source_id", "idempotency_key"],
            set_={
                key: value
                for key, value in values.items()
                if key not in {"user_id", "source_id", "idempotency_key"}
            },
        )
    )


async def ingest_internal_events(
    session: AsyncSession,
    user_id: UUID,
    *,
    trigger: str = "on_demand",
    job_id: UUID | None = None,
) -> dict[str, Any]:
    """Persist one user-scoped batch; raw source payloads are not duplicated."""
    now = datetime.now(UTC)
    run = IntelligencePipelineRun(
        user_id=user_id,
        job_id=job_id,
        source_id="internal.kobiq",
        trigger=trigger,
        status="RUNNING",
        started_at=now,
        metadata_json={
            "sources": [
                "user.financial_records",
                "platform.payments",
                "platform.savings",
            ],
            "bank_transactions": "excluded_until_amount_mapping_is_verified",
        },
    )
    session.add(run)
    await session.commit()
    run_id = run.id

    try:
        events = await collect_internal_events(session, user_id)
        for event in events:
            await _upsert_event(session, user_id, event)
        deleted_count = await _remove_deleted_source_records(session, user_id, events)
        completed_run = await session.get(IntelligencePipelineRun, run_id)
        if completed_run is None:
            raise RuntimeError("Pipeline run disappeared during ingestion")
        completed_run.events_seen = len(events)
        completed_run.events_upserted = len(events)
        completed_run.events_deleted = deleted_count
        completed_run.status = "SUCCEEDED"
        completed_run.completed_at = datetime.now(UTC)
        await session.commit()
    except Exception as exc:
        await session.rollback()
        failed_run = await session.get(IntelligencePipelineRun, run_id)
        if failed_run is not None:
            failed_run.status = "FAILED"
            failed_run.error_type = type(exc).__name__
            failed_run.completed_at = datetime.now(UTC)
            await session.commit()
        logger.exception(
            "intelligence pipeline run failed",
            extra={"run_id": str(run_id)},
        )
        raise

    return {
        "run_id": str(run_id),
        "status": run.status,
        "events_seen": run.events_seen,
        "events_upserted": run.events_upserted,
        "events_deleted": run.events_deleted,
    }
