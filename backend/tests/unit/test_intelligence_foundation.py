from app.modules.intelligence.provenance.evidence import (
    ConfidenceLevel,
    SourceKind,
    confidence_from_freshness,
)
from app.modules.intelligence.source_registry.policies import authority_for
from app.modules.intelligence.source_registry.registry import default_registry


def test_source_registry_contains_expected_core_sources() -> None:
    reg = default_registry()
    ids = {s.source_id for s in reg.list()}
    assert "user.financial_records" in ids
    assert "platform.payments" in ids
    assert "bank.transactions" in ids
    bank = reg.get("bank.transactions")
    assert bank is not None
    assert bank.enabled is True
    assert bank.requires_consent is True
    assert bank.metadata["status"] == "integrated_summary_only"


def test_authority_policy_prefers_official_for_policy_claims() -> None:
    policy = authority_for("official_policy_or_published_statistic")
    assert policy is not None
    assert policy.preferred_order[:3] == (
        SourceKind.OFFICIAL,
        SourceKind.NEWS,
        SourceKind.COMMUNITY,
    )


def test_confidence_scoring_reflects_missing_or_stale_data() -> None:
    assert confidence_from_freshness(has_data=False) == ConfidenceLevel.UNKNOWN
    assert confidence_from_freshness(has_data=True, stale=True) == ConfidenceLevel.LOW
    assert confidence_from_freshness(has_data=True, partial=True) == ConfidenceLevel.MODERATE
    assert (
        confidence_from_freshness(has_data=True, partial=False, stale=False)
        == ConfidenceLevel.HIGH
    )
