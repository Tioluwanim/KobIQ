"""Every query is scoped to one user. Someone else's record looks like a missing one."""

from datetime import UTC, date, datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ConflictError, NotFoundError
from app.modules.financial_profiles.domain import Frequency, Kind
from app.modules.financial_profiles.models import (
    BalanceSnapshot,
    FinancialPreferences,
    FinancialRecord,
)
from app.modules.financial_profiles.schemas import (
    BalanceCreate,
    Preferences,
    RecordCreate,
    RecordUpdate,
    RecordView,
)
from app.modules.intelligence.engine import Entry
from app.modules.payments.jobs import refresh_job
from app.modules.users.models import User
from app.shared.money import quantize

LAGOS = ZoneInfo("Africa/Lagos")
MAX_RECORDS = 500
# A recurring figure nobody has confirmed for this long should not be trusted as current.
STALE_AFTER = timedelta(days=90)


def lagos_today() -> date:
    return datetime.now(LAGOS).date()


def effective_status(record: FinancialRecord) -> str:
    if (
        record.frequency != Frequency.ONE_OFF
        and record.verification_status != "NOVAC_VERIFIED"
        and datetime.now(UTC) - record.confirmed_at > STALE_AFTER
    ):
        return "NEEDS_UPDATE"
    return record.verification_status


def view(record: FinancialRecord) -> RecordView:
    return RecordView(
        id=record.id,
        kind=record.kind,
        name=record.name,
        category=record.category,
        amount=str(quantize(record.amount)),
        currency=record.currency,
        frequency=record.frequency,
        start_date=record.start_date,
        end_date=record.end_date,
        source=record.source,
        verification_status=effective_status(record),
        confirmed_at=record.confirmed_at,
    )


def to_entry(record: FinancialRecord) -> Entry:
    status = effective_status(record)
    return Entry(
        kind=Kind(record.kind),
        name=record.name,
        category=record.category,
        amount=record.amount,
        frequency=Frequency(record.frequency),
        start=record.start_date,
        end=record.end_date,
        estimated=status == "ESTIMATED",
        outdated=status == "NEEDS_UPDATE",
    )


async def create_record(session: AsyncSession, user: User, data: RecordCreate) -> FinancialRecord:
    # Lock the user row so parallel requests cannot slip past the limit.
    await session.execute(select(User.id).where(User.id == user.id).with_for_update())
    count = await session.scalar(
        select(func.count()).select_from(FinancialRecord).where(FinancialRecord.user_id == user.id)
    )
    if (count or 0) >= MAX_RECORDS:
        raise ConflictError(f"You can keep at most {MAX_RECORDS} records. Delete some first.")
    record = FinancialRecord(user_id=user.id, source="user", **data.model_dump())
    session.add(record)
    session.add(refresh_job(user.id))
    await session.commit()
    await session.refresh(record)
    return record


async def list_records(
    session: AsyncSession, user_id: UUID, *, kind: Kind | None, limit: int, offset: int
) -> tuple[list[FinancialRecord], int]:
    conditions = [FinancialRecord.user_id == user_id]
    if kind:
        conditions.append(FinancialRecord.kind == kind.value)
    total = await session.scalar(
        select(func.count()).select_from(FinancialRecord).where(*conditions)
    )
    rows = await session.scalars(
        select(FinancialRecord)
        .where(*conditions)
        .order_by(FinancialRecord.start_date.desc(), FinancialRecord.id)
        .limit(limit)
        .offset(offset)
    )
    return list(rows), total or 0


async def get_record(
    session: AsyncSession, user_id: UUID, record_id: UUID, *, lock: bool = False
) -> FinancialRecord:
    statement = select(FinancialRecord).where(
        FinancialRecord.id == record_id, FinancialRecord.user_id == user_id
    )
    if lock:
        statement = statement.with_for_update()
    record: FinancialRecord | None = await session.scalar(statement)
    if record is None:
        raise NotFoundError("Record not found")
    return record


def _ensure_editable(record: FinancialRecord) -> None:
    if record.verification_status == "NOVAC_VERIFIED":
        raise ConflictError("Verified payment records cannot be changed or deleted")


async def update_record(
    session: AsyncSession, user_id: UUID, record_id: UUID, data: RecordUpdate
) -> FinancialRecord:
    record = await get_record(session, user_id, record_id, lock=True)
    _ensure_editable(record)
    sent = data.model_dump(exclude_unset=True)
    if any(value is None for key, value in sent.items() if key != "end_date"):
        raise AppError("Only end_date can be set to null")
    frequency = sent.get("frequency", record.frequency)
    start = sent.get("start_date", record.start_date)
    end = sent.get("end_date", record.end_date)
    if end is not None and (frequency == Frequency.ONE_OFF or end < start):
        raise AppError("end_date needs a repeating record and must not be before start_date")
    for field, value in sent.items():
        setattr(record, field, value)
    if sent:
        record.confirmed_at = datetime.now(UTC)
    session.add(refresh_job(user_id))
    await session.commit()
    await session.refresh(record)
    return record


async def confirm_record(session: AsyncSession, user_id: UUID, record_id: UUID) -> FinancialRecord:
    record = await get_record(session, user_id, record_id, lock=True)
    _ensure_editable(record)
    record.confirmed_at = datetime.now(UTC)
    session.add(refresh_job(user_id))
    await session.commit()
    await session.refresh(record)
    return record


async def delete_record(session: AsyncSession, user_id: UUID, record_id: UUID) -> None:
    record = await get_record(session, user_id, record_id, lock=True)
    _ensure_editable(record)
    await session.delete(record)
    session.add(refresh_job(user_id))
    await session.commit()


async def entries_for(session: AsyncSession, user_id: UUID) -> list[Entry]:
    rows = await session.scalars(select(FinancialRecord).where(FinancialRecord.user_id == user_id))
    return [to_entry(r) for r in rows]


async def add_balance(session: AsyncSession, user_id: UUID, data: BalanceCreate) -> BalanceSnapshot:
    as_of = data.as_of or lagos_today()
    if as_of > lagos_today():
        raise AppError("A balance cannot be dated in the future")
    snapshot = BalanceSnapshot(
        user_id=user_id,
        amount=data.amount,
        as_of=as_of,
        source="user",
        verification_status=data.verification_status,
    )
    session.add(snapshot)
    session.add(refresh_job(user_id))
    await session.commit()
    return snapshot


async def latest_balance(session: AsyncSession, user_id: UUID) -> BalanceSnapshot | None:
    """Newest date wins; for the same date, the most recent entry corrects the earlier one."""
    result: BalanceSnapshot | None = await session.scalar(
        select(BalanceSnapshot)
        .where(BalanceSnapshot.user_id == user_id)
        .order_by(BalanceSnapshot.as_of.desc(), BalanceSnapshot.created_at.desc())
        .limit(1)
    )
    return result


async def get_preferences(session: AsyncSession, user_id: UUID) -> Preferences:
    stored = await session.get(FinancialPreferences, user_id)
    if stored is None:
        return Preferences()
    return Preferences(
        minimum_buffer=stored.minimum_buffer,
        declared_none=[Kind(k) for k in stored.declared_none],
    )


async def set_preferences(session: AsyncSession, user_id: UUID, data: Preferences) -> Preferences:
    await session.execute(select(User.id).where(User.id == user_id).with_for_update())
    stored = await session.get(FinancialPreferences, user_id)
    if stored is None:
        stored = FinancialPreferences(user_id=user_id)
        session.add(stored)
    stored.minimum_buffer = data.minimum_buffer
    stored.declared_none = sorted({k.value for k in data.declared_none})
    session.add(refresh_job(user_id))
    await session.commit()
    return await get_preferences(session, user_id)
