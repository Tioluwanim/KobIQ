"""Poll the PostgreSQL durable job table for payment reconciliation work."""

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.infrastructure.database.session import create_engine, create_session_factory
from app.modules.intelligence.guardian.events import assess_event
from app.modules.intelligence.storage.models import IntelligenceFinancialEvent
from app.modules.intelligence.twin.snapshots.service import (
    REFRESH_JOB_TYPE,
    run_refresh_job,
)
from app.modules.payments import service
from app.modules.payments.domain import PaymentStatus
from app.modules.payments.models import DurableJob

logger = logging.getLogger(__name__)


def _now() -> datetime:
    return datetime.now(UTC)


async def refresh_insights(session: AsyncSession, job: DurableJob) -> None:
    user_id = UUID(str(job.payload["user_id"]))
    job_result = await run_refresh_job(session, user_id, job_id=job.id)
    if job.payload.get("order_id"):
        event_id = await session.scalar(
            select(IntelligenceFinancialEvent.id).where(
                IntelligenceFinancialEvent.user_id == user_id,
                IntelligenceFinancialEvent.source_id == "platform.payments",
                IntelligenceFinancialEvent.source_record_id == job.payload["order_id"],
                IntelligenceFinancialEvent.status == "SUCCEEDED",
            )
        )
        if event_id:
            await assess_event(session, user_id, event_id)
    job.payload = {**job.payload, "result": job_result}


async def run_once() -> int:
    settings = get_settings()
    engine = create_engine(settings)
    sessions = create_session_factory(engine)
    processed = 0
    try:
        async with sessions() as session:
            job = await session.scalar(
                select(DurableJob)
                .where(
                    DurableJob.status.in_(["PENDING", "FAILED", "RUNNING"]),
                    DurableJob.available_at <= _now(),
                    (DurableJob.locked_until.is_(None)) | (DurableJob.locked_until <= _now()),
                )
                .with_for_update(skip_locked=True)
                .order_by(DurableJob.available_at)
                .limit(1)
            )
            if job is None:
                return 0
            job.status = "RUNNING"
            job.locked_at = _now()
            job.locked_until = _now() + timedelta(minutes=5)
            job.attempts += 1
            await session.commit()

            try:
                if job.job_type == "PAYMENT_VERIFY":
                    order_id = UUID(str(job.payload["order_id"]))
                    user_id = UUID(str(job.payload["user_id"]))
                    order = await service.verify_order(session, settings, user_id, order_id)
                    if order.status in {PaymentStatus.UNKNOWN, PaymentStatus.PENDING}:
                        raise RuntimeError("Payment verification unresolved")
                elif job.job_type == REFRESH_JOB_TYPE:
                    await refresh_insights(session, job)
                else:
                    raise RuntimeError("Unknown durable job type")
                job.status = "COMPLETED"
                job.locked_until = None
                job.last_error = None
            except Exception as exc:
                await session.rollback()
                await session.refresh(job)
                job.last_error = type(exc).__name__
                if job.attempts >= job.max_attempts:
                    job.status = "DEAD_LETTER"
                    job.locked_until = None
                else:
                    job.status = "FAILED"
                    job.available_at = _now() + timedelta(minutes=min(60, 2**job.attempts))
                    job.locked_until = None
                logger.error(
                    "durable job failed",
                    extra={"job_id": str(job.id), "error_type": type(exc).__name__},
                )
            await session.commit()
            processed = 1
    finally:
        await engine.dispose()
    return processed


async def main() -> None:
    while True:
        await run_once()
        await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(main())
