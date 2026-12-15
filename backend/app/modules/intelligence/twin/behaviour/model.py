"""Rule-based financial behaviour features."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal

from app.modules.financial_profiles.domain import Frequency, Kind
from app.modules.intelligence.engine import Entry


@dataclass(frozen=True)
class BehaviourSignal:
    kind: Literal["recurring", "irregular", "spending_change"]
    category: str
    status: Literal["detected", "insufficient_data"]
    evidence: str


def recurring_signals(entries: list[Entry], today: date) -> list[BehaviourSignal]:
    """Return conservative signals for recurring and irregular financial activity."""
    signals: list[BehaviourSignal] = []
    recurring = [
        entry
        for entry in entries
        if entry.frequency is not Frequency.ONE_OFF
        and entry.start <= today
        and (entry.end is None or entry.end >= today)
    ]
    for entry in recurring:
        signals.append(
            BehaviourSignal(
                kind="recurring",
                category=entry.category,
                status="detected",
                evidence=(
                    f"{entry.kind.value} record '{entry.name}' repeats "
                    f"{entry.frequency.value} at {entry.amount} NGN."
                ),
            )
        )

    income = [entry for entry in entries if entry.kind is Kind.INCOME]
    if income and not any(entry.frequency is not Frequency.ONE_OFF for entry in income):
        signals.append(
            BehaviourSignal(
                kind="irregular",
                category="income",
                status="detected",
                evidence=(
                    "Income is represented only by one-off records; do not assume a monthly salary."
                ),
            )
        )
    if not income:
        signals.append(
            BehaviourSignal(
                kind="irregular",
                category="income",
                status="insufficient_data",
                evidence="No income observations are available.",
            )
        )
    return signals
