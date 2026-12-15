"""Persisted, evidence-gated anomaly assessments for verified observed events."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.modules.intelligence.storage.models import (
    IntelligenceFinancialEvent,
    IntelligenceGuardianAssessment,
)

RULES_VERSION = "guardian-robust-mad-v1"
MINIMUM_BASELINE_EVENTS = 10
MAXIMUM_BASELINE_EVENTS = 50
VERIFIED_STATUSES = frozenset({"PLATFORM_CONFIRMED", "PAYMENT_CONFIRMED"})


def _median(values: list[Decimal]) -> Decimal:
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / Decimal("2")


def classify_amount(
    amount: Decimal | None, historical_amounts: list[Decimal]
) -> tuple[str, Decimal | None, Decimal | None, Decimal | None]:
    """Return UNKNOWN until there is enough varied personal history to compare."""
    if amount is None or len(historical_amounts) < MINIMUM_BASELINE_EVENTS:
        return "UNKNOWN", None, None, None
    median = _median(historical_amounts)
    mad = _median([abs(value - median) for value in historical_amounts])
    if mad == 0:
        return "UNKNOWN", None, median, mad
    robust_z = Decimal("0.6745") * (amount - median) / mad
    deviation = abs(robust_z)
    if deviation >= Decimal("3.5"):
        classification = "HIGH_RISK"
    elif deviation >= Decimal("2"):
        classification = "MEDIUM_RISK"
    else:
        classification = "NORMAL"
    return classification, robust_z, median, mad


def _event_key(
    event: IntelligenceFinancialEvent, baseline: list[tuple[UUID, Decimal | None]]
) -> str:
    fingerprint = {
        "event_id": str(event.id),
        "source_id": event.source_id,
        "event_type": event.event_type,
        "direction": event.direction,
        "amount": str(event.amount) if event.amount is not None else None,
        "currency": event.currency,
        "category": event.category,
        "status": event.status,
        "verification_status": event.verification_status,
        "occurred_at": event.occurred_at.isoformat() if event.occurred_at else None,
        "baseline": [(str(event_id), str(amount)) for event_id, amount in baseline],
        "rules_version": RULES_VERSION,
    }
    encoded = json.dumps(fingerprint, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode()).hexdigest()


def _unknown_result(event: IntelligenceFinancialEvent, reason: str) -> dict[str, Any]:
    return {
        "assessment_type": "EVENT",
        "classification": "UNKNOWN",
        "confidence": "UNKNOWN",
        "event_id": str(event.id),
        "assessed_at": datetime.now(UTC).isoformat(),
        "source": {
            "source_id": event.source_id,
            "source_record_id": event.source_record_id,
            "verification_status": event.verification_status,
            "occurred_at": event.occurred_at.isoformat() if event.occurred_at else None,
        },
        "baseline": {"event_count": 0, "median": None, "mad": None, "robust_z": None},
        "evidence": [],
        "explanation": reason,
        "suggested_next_step": "No risk conclusion is supported; verify the event data if needed.",
        "rules_version": RULES_VERSION,
        "limitations": ["An anomaly assessment is not proof of fraud or unauthorized activity."],
    }


async def assess_event(session: AsyncSession, user_id: UUID, event_id: UUID) -> dict[str, Any]:
    event = await session.scalar(
        select(IntelligenceFinancialEvent).where(
            IntelligenceFinancialEvent.id == event_id,
            IntelligenceFinancialEvent.user_id == user_id,
        )
    )
    if event is None:
        raise NotFoundError("Financial event not found")

    baseline_rows: list[tuple[UUID, Decimal | None]] = []
    if (
        event.amount is None
        or event.occurred_at is None
        or event.occurred_at > datetime.now(UTC)
        or event.direction not in {"INFLOW", "OUTFLOW"}
        or event.verification_status not in VERIFIED_STATUSES
    ):
        result = _unknown_result(
            event,
            "This record is not a verified, timestamped cash-flow event with a known amount.",
        )
    else:
        history_rows = list(
            await session.execute(
                select(
                    IntelligenceFinancialEvent.id,
                    IntelligenceFinancialEvent.amount,
                )
                .where(
                    IntelligenceFinancialEvent.user_id == user_id,
                    IntelligenceFinancialEvent.source_id == event.source_id,
                    IntelligenceFinancialEvent.event_type == event.event_type,
                    IntelligenceFinancialEvent.category == event.category,
                    IntelligenceFinancialEvent.direction == event.direction,
                    IntelligenceFinancialEvent.currency == event.currency,
                    IntelligenceFinancialEvent.verification_status.in_(VERIFIED_STATUSES),
                    IntelligenceFinancialEvent.amount.is_not(None),
                    IntelligenceFinancialEvent.occurred_at < event.occurred_at,
                    IntelligenceFinancialEvent.id != event.id,
                )
                .order_by(IntelligenceFinancialEvent.occurred_at.desc())
                .limit(MAXIMUM_BASELINE_EVENTS)
            )
        )
        baseline_rows = [(event_id, amount) for event_id, amount in history_rows]
        amounts = [amount for _, amount in baseline_rows if amount is not None]
        classification, robust_z, median, mad = classify_amount(event.amount, amounts)
        if classification == "UNKNOWN":
            result = _unknown_result(
                event,
                (
                    "There is not enough varied, verified history in the same source, "
                    "category and direction to assess this event."
                ),
            )
            result["baseline"]["event_count"] = len(amounts)
            result["baseline"]["median"] = None if median is None else str(median)
            result["baseline"]["mad"] = None if mad is None else str(mad)
        else:
            now = datetime.now(UTC)
            occurred_at = event.occurred_at
            age_days = max(0, (now - occurred_at).days)
            confidence = "MODERATE" if len(amounts) >= 20 and age_days <= 30 else "LOW"
            result = {
                "assessment_type": "EVENT",
                "classification": classification,
                "confidence": confidence,
                "event_id": str(event.id),
                "assessed_at": now.isoformat(),
                "source": {
                    "source_id": event.source_id,
                    "source_record_id": event.source_record_id,
                    "verification_status": event.verification_status,
                    "occurred_at": occurred_at.isoformat(),
                },
                "freshness": {"event_age_days": age_days},
                "baseline": {
                    "event_count": len(amounts),
                    "median": str(median),
                    "mad": str(mad),
                    "robust_z": str(robust_z),
                },
                "evidence": [
                    {
                        "source_id": event.source_id,
                        "record_id": event.source_record_id,
                        "label": "Verified KobIQ financial event",
                    }
                ],
                "explanation": (
                    "The amount is compared with this user's prior verified events in the "
                    "same source, category and direction. An unusual amount is a review signal, "
                    "not evidence of fraud."
                ),
                "suggested_next_step": (
                    "Review the event details and contact the provider if it is unfamiliar."
                    if classification in {"MEDIUM_RISK", "HIGH_RISK"}
                    else "No action is suggested from this comparison alone."
                ),
                "rules_version": RULES_VERSION,
                "limitations": [
                    "This assessment only covers data available to KobIQ.",
                    "An anomaly assessment is not proof of fraud or unauthorized activity.",
                ],
            }

    idempotency_key = _event_key(event, baseline_rows)
    existing = await session.scalar(
        select(IntelligenceGuardianAssessment).where(
            IntelligenceGuardianAssessment.user_id == user_id,
            IntelligenceGuardianAssessment.idempotency_key == idempotency_key,
        )
    )
    if existing is not None:
        return existing.result

    assessment_id = uuid4()
    result["assessment_id"] = str(assessment_id)
    row = IntelligenceGuardianAssessment(
        id=assessment_id,
        user_id=user_id,
        event_id=event.id,
        assessment_type="EVENT",
        classification=str(result["classification"]),
        rules_version=RULES_VERSION,
        idempotency_key=idempotency_key,
        result=result,
    )
    session.add(row)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        existing = await session.scalar(
            select(IntelligenceGuardianAssessment).where(
                IntelligenceGuardianAssessment.user_id == user_id,
                IntelligenceGuardianAssessment.idempotency_key == idempotency_key,
            )
        )
        if existing is None:
            raise
        return existing.result
    return result


async def record_purchase_assessment(
    session: AsyncSession, user_id: UUID, result: dict[str, Any]
) -> None:
    assessment_id = uuid4()
    row = IntelligenceGuardianAssessment(
        id=assessment_id,
        user_id=user_id,
        event_id=None,
        assessment_type="PURCHASE",
        classification=str(result["decision"]),
        rules_version="guardian-affordability-v1",
        idempotency_key=hashlib.sha256(str(assessment_id).encode()).hexdigest(),
        result=result,
    )
    session.add(row)
    await session.commit()


async def list_assessments(
    session: AsyncSession, user_id: UUID, *, limit: int, offset: int
) -> tuple[list[IntelligenceGuardianAssessment], int]:
    conditions = [IntelligenceGuardianAssessment.user_id == user_id]
    total = await session.scalar(
        select(func.count()).select_from(IntelligenceGuardianAssessment).where(*conditions)
    )
    rows = await session.scalars(
        select(IntelligenceGuardianAssessment)
        .where(*conditions)
        .order_by(
            IntelligenceGuardianAssessment.assessed_at.desc(),
            IntelligenceGuardianAssessment.id,
        )
        .limit(limit)
        .offset(offset)
    )
    return list(rows), total or 0


async def get_assessment(
    session: AsyncSession, user_id: UUID, assessment_id: UUID
) -> IntelligenceGuardianAssessment:
    assessment = await session.scalar(
        select(IntelligenceGuardianAssessment).where(
            IntelligenceGuardianAssessment.id == assessment_id,
            IntelligenceGuardianAssessment.user_id == user_id,
        )
    )
    if assessment is None:
        raise NotFoundError("Guardian assessment not found")
    return assessment


async def mark_assessment(
    session: AsyncSession,
    user_id: UUID,
    assessment_id: UUID,
    *,
    resolve: bool,
) -> IntelligenceGuardianAssessment:
    assessment = await get_assessment(session, user_id, assessment_id)
    now = datetime.now(UTC)
    if resolve:
        assessment.resolved_at = assessment.resolved_at or now
    else:
        assessment.acknowledged_at = assessment.acknowledged_at or now
    await session.commit()
    await session.refresh(assessment)
    return assessment


def assessment_view(assessment: IntelligenceGuardianAssessment) -> dict[str, Any]:
    return {
        "id": str(assessment.id),
        "assessment_type": assessment.assessment_type,
        "classification": assessment.classification,
        "assessed_at": assessment.assessed_at.isoformat(),
        "acknowledged_at": (
            assessment.acknowledged_at.isoformat() if assessment.acknowledged_at else None
        ),
        "resolved_at": assessment.resolved_at.isoformat() if assessment.resolved_at else None,
        "result": assessment.result,
    }
