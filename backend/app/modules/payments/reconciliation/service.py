"""PostgreSQL-backed durable payment reconciliation jobs."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.payments.models import DurableJob


def _now() -> datetime:
    return datetime.now(UTC)


async def enqueue(
    session: AsyncSession,
    *,
    job_type: str,
    deduplication_key: str,
    payload: dict[str, object],
    delay_seconds: int = 0,
) -> DurableJob:
    existing = await session.scalar(
        select(DurableJob).where(
            DurableJob.job_type == job_type,
            DurableJob.deduplication_key == deduplication_key,
        )
    )
    if existing:
        return existing
    job = DurableJob(
        job_type=job_type,
        deduplication_key=deduplication_key,
        payload=payload,
        status="PENDING",
        available_at=_now() + timedelta(seconds=delay_seconds),
        attempts=0,
        max_attempts=8,
    )
    session.add(job)
    await session.commit()
    await session.refresh(job)
    return job
