"""Data quality checks for normalized data."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta


@dataclass(frozen=True)
class Freshness:
    status: str  # fresh|stale|unknown
    age_seconds: int | None


def freshness(observed_at: datetime | None, *, max_age: timedelta) -> Freshness:
    if observed_at is None:
        return Freshness("unknown", None)
    now = datetime.now(UTC)
    age = int((now - observed_at).total_seconds())
    return Freshness("stale" if age > max_age.total_seconds() else "fresh", age)
