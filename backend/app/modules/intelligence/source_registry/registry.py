"""Source registry.

Sources are configured, not hardcoded into pipeline logic.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.modules.intelligence.provenance.evidence import SourceKind, TrustLevel


@dataclass(frozen=True)
class SourceConfig:
    source_id: str
    kind: SourceKind
    label: str
    provider: str
    url: str | None = None
    source_type: str = "internal"  # internal|api|rss|dataset|webhook|manual|web
    trust: TrustLevel = TrustLevel.MEDIUM
    geographic_coverage: str = "NG"
    permitted_use: str = "internal_product_context"
    update_frequency: str | None = None  # e.g. hourly/daily/on_demand
    requires_consent: bool = False
    requires_credentials: bool = False
    enabled: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)


class SourceRegistry:
    def __init__(self) -> None:
        self._sources: dict[str, SourceConfig] = {}

    def register(self, source: SourceConfig) -> None:
        self._sources[source.source_id] = source

    def get(self, source_id: str) -> SourceConfig | None:
        return self._sources.get(source_id)

    def list(
        self, *, kind: SourceKind | None = None, enabled_only: bool = False
    ) -> list[SourceConfig]:
        items = list(self._sources.values())
        if kind is not None:
            items = [s for s in items if s.kind == kind]
        if enabled_only:
            items = [s for s in items if s.enabled]
        return sorted(items, key=lambda s: (s.kind.value, s.source_id))

    def as_dict(self) -> dict[str, Any]:
        return {
            "sources": [
                {
                    "source_id": s.source_id,
                    "kind": s.kind.value,
                    "label": s.label,
                    "provider": s.provider,
                    "url": s.url,
                    "source_type": s.source_type,
                    "trust": s.trust.value,
                    "geographic_coverage": s.geographic_coverage,
                    "permitted_use": s.permitted_use,
                    "update_frequency": s.update_frequency,
                    "requires_consent": s.requires_consent,
                    "requires_credentials": s.requires_credentials,
                    "enabled": s.enabled,
                    "metadata": s.metadata,
                }
                for s in self.list()
            ]
        }


def default_registry() -> SourceRegistry:
    reg = SourceRegistry()
    reg.register(
        SourceConfig(
            source_id="user.financial_records",
            kind=SourceKind.USER,
            label="User financial records",
            provider="kobiq.financial_profiles",
            source_type="internal",
            trust=TrustLevel.AUTHORITATIVE,
            update_frequency="on_demand",
            requires_consent=True,
            enabled=True,
            metadata={"authority_for": "user_stated_intent_and_self_reported_finances"},
        )
    )
    reg.register(
        SourceConfig(
            source_id="user.preferences",
            kind=SourceKind.USER,
            label="User financial preferences/context",
            provider="kobiq.financial_profiles",
            source_type="internal",
            trust=TrustLevel.AUTHORITATIVE,
            update_frequency="on_demand",
            requires_consent=True,
            enabled=True,
        )
    )
    reg.register(
        SourceConfig(
            source_id="bank.transactions",
            kind=SourceKind.BANK,
            label="Connected bank transactions (provider-independent)",
            provider="kobiq.bank_connections",
            source_type="internal_contract",
            trust=TrustLevel.HIGH,
            update_frequency="on_sync",
            requires_consent=True,
            enabled=True,
            metadata={
                "status": "integrated_summary_only",
                "note": (
                    "Read-only summaries are available for connected accounts with granted "
                    "consent. The current bounded transaction sample is not a complete ledger "
                    "and is excluded from deterministic financial totals."
                ),
            },
        )
    )
    reg.register(
        SourceConfig(
            source_id="platform.payments",
            kind=SourceKind.PLATFORM,
            label="KobIQ confirmed payments",
            provider="kobiq.payments",
            source_type="internal",
            trust=TrustLevel.AUTHORITATIVE,
            update_frequency="on_event",
            requires_consent=True,
            enabled=True,
            metadata={"authority_for": "confirmed_kobiq_payment_state"},
        )
    )
    reg.register(
        SourceConfig(
            source_id="platform.savings",
            kind=SourceKind.PLATFORM,
            label="KobIQ savings activity",
            provider="kobiq.savings",
            source_type="internal",
            trust=TrustLevel.AUTHORITATIVE,
            update_frequency="on_event",
            requires_consent=True,
            enabled=True,
        )
    )
    reg.register(
        SourceConfig(
            source_id="platform.opportunities",
            kind=SourceKind.PLATFORM,
            label="KobIQ opportunities interactions/records",
            provider="kobiq.opportunities",
            source_type="internal",
            trust=TrustLevel.HIGH,
            update_frequency="on_demand",
            requires_consent=True,
            enabled=True,
        )
    )
    for sid, label, url in [
        ("official.cbn", "Central Bank of Nigeria publications/rates", "https://www.cbn.gov.ng/"),
        ("official.nbs", "National Bureau of Statistics", "https://www.nigerianstat.gov.ng/"),
        ("official.nnpc_fuel", "Official fuel price publications", None),
        ("official.university", "Official university announcements/calendars", None),
    ]:
        reg.register(
            SourceConfig(
                source_id=sid,
                kind=SourceKind.OFFICIAL,
                label=label,
                provider=sid.split(".", 1)[1],
                url=url,
                source_type="web",
                trust=TrustLevel.HIGH,
                update_frequency="on_demand",
                requires_consent=False,
                requires_credentials=False,
                enabled=False,
                metadata={"status": "connector_config_required"},
            )
        )
    reg.register(
        SourceConfig(
            source_id="news.rss_configured",
            kind=SourceKind.NEWS,
            label="Configured RSS/news feeds",
            provider="configured_news",
            source_type="rss",
            trust=TrustLevel.MEDIUM,
            update_frequency="hourly",
            requires_credentials=False,
            enabled=False,
            metadata={"status": "connector_config_required"},
        )
    )
    reg.register(
        SourceConfig(
            source_id="community.public_sources",
            kind=SourceKind.COMMUNITY,
            label="Approved public community sources",
            provider="configured_community",
            source_type="web",
            trust=TrustLevel.UNVERIFIED,
            update_frequency="on_demand",
            requires_credentials=False,
            enabled=False,
            metadata={
                "status": "connector_config_required",
                "notes": "Public only; no private groups/auth bypass.",
            },
        )
    )
    reg.register(
        SourceConfig(
            source_id="web.approved_public",
            kind=SourceKind.WEB,
            label="Approved public web sources",
            provider="configured_web",
            source_type="web",
            trust=TrustLevel.LOW,
            update_frequency="on_demand",
            requires_credentials=False,
            enabled=False,
            metadata={"status": "connector_config_required"},
        )
    )
    return reg
