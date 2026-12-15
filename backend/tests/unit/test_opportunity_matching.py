from datetime import date
from uuid import uuid4

from app.modules.intelligence.agents.opportunities.matching import rank_opportunities
from app.modules.opportunities.schemas import PublicOpportunity


def _opportunity(*, organiser_verified: bool) -> PublicOpportunity:
    return PublicOpportunity(
        id=uuid4(),
        category="scholarship_grant",
        title="Engineering scholarship",
        organiser="Lagos University",
        description="Scholarship for engineering students in Lagos",
        eligibility="Engineering undergraduate at Lagos University",
        participation_instructions="Contact the organiser for information",
        opens_on=None,
        closes_on=date(2027, 1, 15),
        fee_amount=None,
        financial_requirements=None,
        organiser_verified=organiser_verified,
        verification_note="Moderator checked organiser details" if organiser_verified else None,
        is_open=True,
        published_at=None,
    )


def test_opportunity_matching_is_explainable_and_does_not_assert_eligibility() -> None:
    ranked = rank_opportunities(
        [_opportunity(organiser_verified=True)],
        institution="Lagos University",
        study_level="undergraduate",
        financial_aim="scholarship",
        today=date(2027, 1, 1),
    )

    item = ranked[0]
    assert item["eligibility"] == "NEEDS_REVIEW"
    assert item["match_score"] > 0
    assert "institution" in item["qualification_evidence"]
    assert item["source"]["organiser_verified"] is True
    assert item["benefits"] is None
    assert item["application_url"] is None


def test_missing_profile_fields_are_not_treated_as_eligibility_evidence() -> None:
    ranked = rank_opportunities(
        [_opportunity(organiser_verified=False)],
        institution=None,
        study_level=None,
        financial_aim=None,
        today=date(2027, 1, 1),
    )

    assert ranked[0]["eligibility"] == "NEEDS_REVIEW"
    assert ranked[0]["missing_profile_information"] == [
        "institution",
        "study_level",
        "financial_aim",
    ]
