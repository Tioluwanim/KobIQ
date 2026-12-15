"""Provenance and confidence primitives.

Confidence is rule-based and documented, not LLM intuition.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any


class SourceKind(StrEnum):
    USER = "user"
    BANK = "bank"
    PLATFORM = "platform"
    OFFICIAL = "official"
    NEWS = "news"
    COMMUNITY = "community"
    WEB = "web"
    DERIVED = "derived"


class TrustLevel(StrEnum):
    AUTHORITATIVE = "authoritative"  # for its domain (e.g. user intent, verified bank txn)
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNVERIFIED = "unverified"


class ClaimStatus(StrEnum):
    CONFIRMED = "confirmed"
    USER_REPORTED = "user_reported"
    OBSERVED = "observed"
    EXTERNAL_REPORTED = "external_reported"
    ESTIMATED = "estimated"
    PREDICTED = "predicted"
    DISPUTED = "disputed"
    UNKNOWN = "unknown"


class ConfidenceLevel(StrEnum):
    HIGH = "high"
    MODERATE = "moderate"
    LOW = "low"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class SourceRef:
    source_id: str
    kind: SourceKind
    label: str
    url: str | None = None
    publisher: str | None = None
    trust: TrustLevel = TrustLevel.MEDIUM
    retrieved_at: datetime | None = None
    published_at: datetime | None = None
    event_at: datetime | None = None


@dataclass(frozen=True)
class Evidence:
    claim: str
    status: ClaimStatus
    confidence: ConfidenceLevel
    sources: tuple[SourceRef, ...] = ()
    notes: tuple[str, ...] = ()
    conflicts: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return {
            "claim": self.claim,
            "status": self.status.value,
            "confidence": self.confidence.value,
            "sources": [
                {
                    "source_id": s.source_id,
                    "kind": s.kind.value,
                    "label": s.label,
                    "url": s.url,
                    "publisher": s.publisher,
                    "trust": s.trust.value,
                    "retrieved_at": s.retrieved_at.isoformat() if s.retrieved_at else None,
                    "published_at": s.published_at.isoformat() if s.published_at else None,
                    "event_at": s.event_at.isoformat() if s.event_at else None,
                }
                for s in self.sources
            ],
            "notes": list(self.notes),
            "conflicts": list(self.conflicts),
        }


def now_utc() -> datetime:
    return datetime.now(UTC)


def confidence_from_freshness(
    *,
    has_data: bool,
    stale: bool = False,
    partial: bool = False,
    corroborated: bool = False,
) -> ConfidenceLevel:
    """Documented rule-based confidence.

    - high: data present, fresh, not partial (and optionally corroborated)
    - moderate: data present but partial/stale-ish
    - low: stale or very partial
    - unknown: no usable data
    """
    if not has_data:
        return ConfidenceLevel.UNKNOWN
    if stale:
        return ConfidenceLevel.LOW
    if partial:
        return ConfidenceLevel.MODERATE
    return ConfidenceLevel.HIGH if corroborated or not partial else ConfidenceLevel.MODERATE
