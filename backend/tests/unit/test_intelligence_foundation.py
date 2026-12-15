from uuid import uuid4

from app.modules.intelligence.confidence.scoring import confidence_from_freshness
from app.modules.intelligence.models import ConfidenceLevel, IntelligenceInsight
from app.modules.intelligence.provenance.evidence import (
    Evidence,
    SourceKind,
    TrustLevel,
    combine_evidence,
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
    assert bank.enabled is False
    assert bank.requires_consent is True


def test_authority_policy_prefers_official_for_policy_claims() -> None:
    policy = authority_for("official_policy_or_published_statistic")
    assert policy is not None
    assert policy.preferred_order[:3] == (
        SourceKind.OFFICIAL,
        SourceKind.NEWS,
        SourceKind.COMMUNITY,
    )


def test_confidence_scoring_reflects_missing_or_stale_data() -> None:
    assert confidence_from_freshness(has_data=False) == ConfidenceLevel.INSUFFICIENT_DATA
    assert confidence_from_freshness(has_data=True, stale=True) == ConfidenceLevel.LOW
    assert confidence_from_freshness(has_data=True, partial=True) == ConfidenceLevel.MODERATE
    assert (
        confidence_from_freshness(has_data=True, partial=False, stale=False)
        == ConfidenceLevel.HIGH
    )


def test_combine_evidence_downgrades_unverified_conflicts() -> None:
    evidence = combine_evidence(
        (
            Evidence(
                id="c1",
                claim="Price up",
                source_id="community.x",
                source_kind=SourceKind.COMMUNITY,
                label="Public posts",
                trust=TrustLevel.UNVERIFIED,
            ),
            Evidence(
                id="o1",
                claim="Price stable",
                source_id="official.cbn",
                source_kind=SourceKind.OFFICIAL,
                label="Official publication",
                trust=TrustLevel.HIGH,
            ),
        ),
        preferred_order=authority_for("official_policy_or_published_statistic").preferred_order,
    )
    assert evidence.conflict is True
    assert evidence.verified_count == 1
    assert evidence.best_supported_claim == "Price stable"


def test_insight_serializes_provenance_and_explanation() -> None:
    insight = IntelligenceInsight(
        user_id=uuid4(),
        insight_type="guardian.alert.test",
        domain="guardian",
        severity="warning",
        confidence=ConfidenceLevel.MODERATE,
        title="Test",
        message="Test message",
        explanation="Because the data says so.",
        recommended_action="Do the safe thing.",
    )
    d = insight.as_dict()
    assert d["confidence"] == "moderate"
    assert d["explanation"] == "Because the data says so."
    assert d["recommended_action"] == "Do the safe thing."
