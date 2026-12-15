from datetime import UTC, datetime, timedelta

from app.modules.intelligence.provenance.evidence import (
    ClaimStatus,
    ConfidenceLevel,
    Evidence,
    SourceKind,
    SourceRef,
    TrustLevel,
    confidence_from_freshness,
)
from app.modules.intelligence.source_registry.policies import authority_for
from app.modules.intelligence.source_registry.registry import default_registry
from app.modules.intelligence.validation.quality import freshness


def test_default_registry_contains_core_sources():
    reg = default_registry()
    ids = {s.source_id for s in reg.list()}
    assert "user.financial_records" in ids
    assert "bank.transactions" in ids
    assert "platform.payments" in ids
    assert "news.rss_configured" in ids
    assert "community.public_sources" in ids
    # external connectors are registered but disabled by default
    bank = reg.get("bank.transactions")
    assert bank is not None and bank.enabled is False and bank.requires_credentials is True


def test_authority_policy_prefers_user_intent_and_official_policy():
    user_rule = authority_for("user_intent")
    assert user_rule is not None
    assert user_rule.preferred_order[0] == SourceKind.USER

    policy = authority_for("official_policy_or_published_statistic")
    assert policy is not None
    assert policy.preferred_order[:3] == (SourceKind.OFFICIAL, SourceKind.NEWS, SourceKind.COMMUNITY)


def test_confidence_from_freshness_rules():
    assert confidence_from_freshness(has_data=False) == ConfidenceLevel.UNKNOWN
    assert confidence_from_freshness(has_data=True, stale=True) == ConfidenceLevel.LOW
    assert confidence_from_freshness(has_data=True, partial=True) == ConfidenceLevel.MODERATE
    assert confidence_from_freshness(has_data=True, partial=False, stale=False) == ConfidenceLevel.HIGH


def test_freshness_marks_old_data_stale():
    old = datetime.now(UTC) - timedelta(days=40)
    f = freshness(old, max_age=timedelta(days=30))
    assert f.status == "stale"
    assert f.age_seconds is not None and f.age_seconds > 30 * 24 * 3600


def test_evidence_serializes_sources():
    ev = Evidence(
        claim="Transport costs may be rising",
        status=ClaimStatus.EXTERNAL_REPORTED,
        confidence=ConfidenceLevel.LOW,
        sources=(SourceRef(source_id="community.public_sources", kind=SourceKind.COMMUNITY, label="Public posts", trust=TrustLevel.UNVERIFIED),),
        notes=("Unverified community signal",),
    )
    d = ev.as_dict()
    assert d["status"] == "external_reported"
    assert d["sources"][0]["kind"] == "community"
    assert d["confidence"] == "low"
