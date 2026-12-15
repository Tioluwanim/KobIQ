"""Source authority/conflict policies.

These rules are deterministic and documented.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.modules.intelligence.provenance.evidence import SourceKind


@dataclass(frozen=True)
class AuthorityRule:
    domain: str
    preferred_order: tuple[SourceKind, ...]
    note: str


AUTHORITY_RULES: tuple[AuthorityRule, ...] = (
    AuthorityRule(
        domain="user_intent",
        preferred_order=(SourceKind.USER,),
        note="A direct user statement is authoritative for the user's stated intention/plan.",
    ),
    AuthorityRule(
        domain="user_self_reported_financial_record",
        preferred_order=(SourceKind.USER,),
        note=(
            "User-reported records are authoritative as reports; they may be marked stale or "
            "estimated."
        ),
    ),
    AuthorityRule(
        domain="kobiq_confirmed_payment",
        preferred_order=(SourceKind.PLATFORM,),
        note=(
            "Confirmed KobIQ platform records are authoritative for confirmed platform "
            "operations."
        ),
    ),
    AuthorityRule(
        domain="bank_account_transaction_observation",
        preferred_order=(SourceKind.BANK, SourceKind.USER),
        note=(
            "A verified bank transaction is stronger evidence that an account transaction "
            "occurred; user context may explain it."
        ),
    ),
    AuthorityRule(
        domain="official_policy_or_published_statistic",
        preferred_order=(
            SourceKind.OFFICIAL,
            SourceKind.NEWS,
            SourceKind.COMMUNITY,
            SourceKind.WEB,
        ),
        note=(
            "Official publications are generally stronger evidence for formal policy/statistics "
            "than news, community, or web signals."
        ),
    ),
    AuthorityRule(
        domain="market_or_price_signal",
        preferred_order=(
            SourceKind.OFFICIAL,
            SourceKind.WEB,
            SourceKind.NEWS,
            SourceKind.COMMUNITY,
        ),
        note=(
            "Community signals are useful for trend detection but are unverified unless "
            "corroborated."
        ),
    ),
)


def authority_for(domain: str) -> AuthorityRule | None:
    for rule in AUTHORITY_RULES:
        if rule.domain == domain:
            return rule
    return None
