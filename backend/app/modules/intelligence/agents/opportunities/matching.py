"""Transparent opportunity ranking over the existing published-opportunity catalogue."""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from app.modules.opportunities.schemas import PublicOpportunity

_WORD = re.compile(r"[a-z0-9]+")
_CATEGORY_BOOST = {"scholarship_grant": 2, "student_earning": 1}


def _tokens(value: str | None) -> set[str]:
    return set(_WORD.findall((value or "").casefold()))


def rank_opportunity(
    opportunity: PublicOpportunity,
    *,
    institution: str | None,
    study_level: str | None,
    financial_aim: str | None,
    today: date,
) -> dict[str, Any]:
    profile_fields = {
        "institution": institution,
        "study_level": study_level,
        "financial_aim": financial_aim,
    }
    description_tokens = _tokens(
        " ".join(
            (
                opportunity.title,
                opportunity.organiser,
                opportunity.description,
                opportunity.eligibility,
            )
        )
    )
    matched_fields: list[str] = []
    matched_terms: dict[str, list[str]] = {}
    score = _CATEGORY_BOOST.get(opportunity.category, 0)
    for field, value in profile_fields.items():
        terms = _tokens(value)
        matches = sorted(terms & description_tokens)
        if matches:
            matched_fields.append(field)
            matched_terms[field] = matches
            score += min(3, len(matches))

    if opportunity.organiser_verified:
        score += 2
    deadline_days = (
        (opportunity.closes_on - today).days if opportunity.closes_on is not None else None
    )
    if deadline_days is not None and 0 <= deadline_days <= 30:
        score += 1

    missing_profile = [field for field, value in profile_fields.items() if not value]
    return {
        "opportunity": opportunity.model_dump(mode="json"),
        "match_score": score,
        "eligibility": "NEEDS_REVIEW",
        "why_matched": [
            f"Profile {field.replace('_', ' ')} overlaps with listing text: " + ", ".join(terms)
            for field, terms in matched_terms.items()
        ],
        "qualification_evidence": matched_terms,
        "missing_qualifications": [
            "The listing's free-text eligibility has not been validated against "
            "structured qualifications."
        ],
        "missing_profile_information": missing_profile,
        "benefits": None,
        "required_documents": None,
        "application_url": None,
        "source": {
            "source_id": "kobiq.opportunities",
            "organiser_verified": opportunity.organiser_verified,
            "verification_note": opportunity.verification_note,
            "published_at": (
                opportunity.published_at.isoformat()
                if opportunity.published_at is not None
                else None
            ),
        },
        "deadline": (None if opportunity.closes_on is None else opportunity.closes_on.isoformat()),
        "deadline_days_remaining": deadline_days,
        "ranking_method": "deterministic_profile_text_overlap_v1",
        "limitations": [
            "Eligibility is not guaranteed; mandatory qualifications are unstructured.",
            "Benefits, required documents and external application links are not "
            "structured in this catalogue.",
        ],
    }


def rank_opportunities(
    opportunities: list[PublicOpportunity],
    *,
    institution: str | None,
    study_level: str | None,
    financial_aim: str | None,
    today: date,
) -> list[dict[str, Any]]:
    ranked = [
        rank_opportunity(
            opportunity,
            institution=institution,
            study_level=study_level,
            financial_aim=financial_aim,
            today=today,
        )
        for opportunity in opportunities
    ]
    return sorted(
        ranked,
        key=lambda item: (
            -int(item["match_score"]),
            item["deadline_days_remaining"]
            if item["deadline_days_remaining"] is not None
            else 10**9,
            str(item["opportunity"]["id"]),
        ),
    )
