"""Persistence and retrieval for deterministic, versioned Twin snapshots."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.intelligence.pipeline.service import ingest_internal_events
from app.modules.intelligence.storage.models import IntelligenceTwinSnapshot
from app.modules.intelligence.twin.state.model import build_twin_snapshot
from app.modules.payments.models import DurableJob
from app.modules.users.models import User

FEATURE_VERSION = "twin-features-v1"
REFRESH_JOB_TYPE = "INTELLIGENCE_TWIN_REFRESH"
SNAPSHOT_RETENTION_DAYS = 365
MAXIMUM_SNAPSHOTS_PER_USER = 100


async def _prune_snapshots(session: AsyncSession, user_id: UUID) -> None:
    cutoff = datetime.now(UTC) - timedelta(days=SNAPSHOT_RETENTION_DAYS)
    await session.execute(
        delete(IntelligenceTwinSnapshot).where(
            IntelligenceTwinSnapshot.user_id == user_id,
            IntelligenceTwinSnapshot.created_at < cutoff,
        )
    )
    excess = list(
        await session.scalars(
            select(IntelligenceTwinSnapshot)
            .where(IntelligenceTwinSnapshot.user_id == user_id)
            .order_by(
                IntelligenceTwinSnapshot.created_at.desc(),
                IntelligenceTwinSnapshot.id,
            )
            .offset(MAXIMUM_SNAPSHOTS_PER_USER)
        )
    )
    for old_snapshot in excess:
        await session.delete(old_snapshot)


def _snapshot_hash(snapshot: dict[str, Any]) -> str:
    stable = {key: value for key, value in snapshot.items() if key != "generated_at"}
    encoded = json.dumps(stable, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


async def persist_snapshot(
    session: AsyncSession, user_id: UUID, snapshot: dict[str, Any]
) -> IntelligenceTwinSnapshot:
    current_bank = snapshot.get("environmental_context", {}).get("bank_context", {})
    if not current_bank.get("connected", False):
        stored_snapshots = await session.scalars(
            select(IntelligenceTwinSnapshot).where(IntelligenceTwinSnapshot.user_id == user_id)
        )
        for stored in stored_snapshots:
            old_environment = stored.snapshot.get("environmental_context")
            old_bank = (
                old_environment.get("bank_context") if isinstance(old_environment, dict) else {}
            )
            if isinstance(old_bank, dict) and old_bank.get("connected") is True:
                await session.delete(stored)

    snapshot_hash = _snapshot_hash(snapshot)
    generated_at = datetime.fromisoformat(str(snapshot["generated_at"]))
    source_references = snapshot["provenance"]["sources_used"]
    values = {
        "user_id": user_id,
        "snapshot_version": int(snapshot["snapshot_version"]),
        "feature_version": FEATURE_VERSION,
        "model_version": str(snapshot["model_version"]),
        "engine_version": str(snapshot["engine_version"]),
        "as_of": generated_at,
        "snapshot_hash": snapshot_hash,
        "source_references": source_references,
        "data_quality": snapshot["data_quality"],
        "snapshot": snapshot,
    }
    statement = (
        insert(IntelligenceTwinSnapshot)
        .values(**values)
        .on_conflict_do_nothing(index_elements=["user_id", "snapshot_hash"])
        .returning(IntelligenceTwinSnapshot.id)
    )
    snapshot_id = await session.scalar(statement)
    if snapshot_id is None:
        found = await session.scalar(
            select(IntelligenceTwinSnapshot).where(
                IntelligenceTwinSnapshot.user_id == user_id,
                IntelligenceTwinSnapshot.snapshot_hash == snapshot_hash,
            )
        )
        if found is None:
            raise RuntimeError("Twin snapshot was not persisted or found after an idempotent retry")
        await _prune_snapshots(session, user_id)
        return found

    await session.flush()
    persisted = await session.get(IntelligenceTwinSnapshot, snapshot_id)
    if persisted is None:
        raise RuntimeError("Persisted Twin snapshot could not be loaded")
    await _prune_snapshots(session, user_id)
    return persisted


async def list_snapshots(
    session: AsyncSession, user_id: UUID, *, limit: int, offset: int
) -> tuple[list[IntelligenceTwinSnapshot], int]:
    total = await session.scalar(
        select(func.count())
        .select_from(IntelligenceTwinSnapshot)
        .where(IntelligenceTwinSnapshot.user_id == user_id)
    )
    rows = await session.scalars(
        select(IntelligenceTwinSnapshot)
        .where(IntelligenceTwinSnapshot.user_id == user_id)
        .order_by(IntelligenceTwinSnapshot.created_at.desc(), IntelligenceTwinSnapshot.id)
        .limit(limit)
        .offset(offset)
    )
    return list(rows), total or 0


async def enqueue_refresh(session: AsyncSession, user_id: UUID) -> DurableJob:
    await session.execute(select(User.id).where(User.id == user_id).with_for_update())
    active = await session.scalar(
        select(DurableJob)
        .where(
            DurableJob.job_type == REFRESH_JOB_TYPE,
            DurableJob.deduplication_key.like(f"{user_id}:%"),
            DurableJob.status.in_(("PENDING", "RUNNING", "FAILED")),
        )
        .order_by(DurableJob.created_at.desc())
        .limit(1)
    )
    if active is not None:
        return active

    job = DurableJob(
        job_type=REFRESH_JOB_TYPE,
        deduplication_key=f"{user_id}:{uuid4().hex}",
        payload={"user_id": str(user_id)},
        status="PENDING",
        available_at=datetime.now(UTC),
    )
    session.add(job)
    await session.commit()
    await session.refresh(job)
    return job


async def get_refresh_job(session: AsyncSession, user_id: UUID, job_id: UUID) -> DurableJob | None:
    return await session.scalar(
        select(DurableJob).where(
            DurableJob.id == job_id,
            DurableJob.job_type == REFRESH_JOB_TYPE,
            DurableJob.deduplication_key.like(f"{user_id}:%"),
        )
    )


async def run_refresh_job(
    session: AsyncSession, user_id: UUID, *, job_id: UUID | None = None
) -> dict[str, Any]:
    pipeline = await ingest_internal_events(session, user_id, trigger="twin_refresh", job_id=job_id)
    snapshot = await build_twin_snapshot(session, user_id)
    bank_context = snapshot["environmental_context"]["bank_context"]
    stored_snapshots = await session.scalars(
        select(IntelligenceTwinSnapshot).where(IntelligenceTwinSnapshot.user_id == user_id)
    )
    invalidated = 0
    for stored in stored_snapshots:
        environmental = stored.snapshot.get("environmental_context")
        stored_bank = environmental.get("bank_context") if isinstance(environmental, dict) else {}
        bank_was_connected = isinstance(stored_bank, dict) and stored_bank.get("connected") is True
        if pipeline["events_deleted"] > 0 or (
            not bank_context.get("connected", False) and bank_was_connected
        ):
            await session.delete(stored)
            invalidated += 1
    persisted = await persist_snapshot(session, user_id, snapshot)
    await session.commit()
    return {
        "pipeline_run_id": pipeline["run_id"],
        "pipeline_events_seen": pipeline["events_seen"],
        "pipeline_events_upserted": pipeline["events_upserted"],
        "pipeline_events_deleted": pipeline["events_deleted"],
        "snapshots_invalidated": invalidated,
        "snapshot_id": str(persisted.id),
        "snapshot_hash": persisted.snapshot_hash,
    }


def job_status(job: DurableJob) -> dict[str, Any]:
    return {
        "job_id": str(job.id),
        "status": job.status,
        "attempts": job.attempts,
        "created_at": job.created_at.isoformat(),
        "updated_at": job.updated_at.isoformat(),
        "available_at": job.available_at.isoformat(),
        "error": job.last_error,
        "result": job.payload.get("result"),
    }
