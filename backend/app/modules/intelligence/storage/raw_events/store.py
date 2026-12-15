"""Append-only in-memory/raw-event capture interface.

Production persistence should use DB tables in a future migration; this module
defines the shape and a safe no-op/structured in-process record for now.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4


@dataclass(frozen=True)
class RawEvent:
    id: UUID
    source_id: str
    source_kind: str
    user_id: UUID | None
    occurred_at: datetime | None
    collected_at: datetime
    payload: dict[str, Any]
    payload_hash: str | None = None
    notes: tuple[str, ...] = ()


def make_raw_event(
    *,
    source_id: str,
    source_kind: str,
    user_id: UUID | None,
    payload: dict[str, Any],
    occurred_at: datetime | None = None,
    payload_hash: str | None = None,
    notes: tuple[str, ...] = (),
) -> RawEvent:
    return RawEvent(
        id=uuid4(),
        source_id=source_id,
        source_kind=source_kind,
        user_id=user_id,
        occurred_at=occurred_at,
        collected_at=datetime.now(UTC),
        payload=payload,
        payload_hash=payload_hash,
        notes=notes,
    )
