import calendar
import random
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.modules.financial_profiles.domain import Frequency, Kind
from app.modules.intelligence.engine import (
    Basis,
    Entry,
    Verdict,
    add_months,
    affordability,
    month_summary,
    occurrences,
    savings_progress,
    spending_breakdown,
    upcoming_commitments,
)
from app.modules.intelligence.twin.behaviour.model import recurring_signals

TODAY = date(2026, 12, 13)


def entry(
    kind: Kind,
    amount: str,
    frequency: Frequency = Frequency.MONTHLY,
    start: date = date(2026, 12, 1),
    **extra: object,
) -> Entry:
    fields: dict[str, object] = {"name": kind.value, "category": "general", **extra}
    return Entry(kind, amount=Decimal(amount), frequency=frequency, start=start, **fields)  # type: ignore[arg-type]


def _naive(item: Entry, first: date, last: date) -> list[date]:
    """The obvious, slow definition: walk every day and ask whether the entry falls on it."""
    found = []
    day = item.start
    while day <= last and (item.end is None or day <= item.end):
        month_end = calendar.monthrange(day.year, day.month)[1]
        on_day = day.day == min(item.start.day, month_end)
        match item.frequency:
            case Frequency.ONE_OFF:
                hit = day == item.start
            case Frequency.DAILY:
                hit = True
            case Frequency.WEEKLY:
                hit = (day - item.start).days % 7 == 0
            case Frequency.MONTHLY:
                hit = on_day
            case Frequency.YEARLY:
                hit = on_day and day.month == item.start.month
        if hit and day >= first:
            found.append(day)
        day += timedelta(days=1)
    return found


def test_recurrence_matches_a_day_by_day_definition() -> None:
    rng = random.Random(2026)  # noqa: S311 - reproducible test data
    origin = date(2023, 1, 1)
    for _ in range(1500):
        start = origin + timedelta(days=rng.randrange(1500))
        first = origin + timedelta(days=rng.randrange(1800))
        last = first + timedelta(days=rng.randrange(400))
        end = start + timedelta(days=rng.randrange(900)) if rng.random() < 0.3 else None
        item = entry(Kind.EXPENSE, "1", rng.choice(list(Frequency)), start, end=end)
        assert list(occurrences(item, first, last)) == _naive(item, first, last), (
            item,
            first,
            last,
        )


def test_month_end_dates_do_not_drift() -> None:
    rent = entry(Kind.COMMITMENT, "1", start=date(2027, 1, 31))
    days = list(occurrences(rent, date(2027, 1, 1), date(2027, 4, 30)))
    assert days == [date(2027, 1, 31), date(2027, 2, 28), date(2027, 3, 31), date(2027, 4, 30)]
    assert add_months(date(2028, 2, 29), 12) == date(2029, 2, 28)


def test_missing_information_is_unknown_not_zero() -> None:
    result = month_summary([], 2026, 12, frozenset(), TODAY)
    assert result.income.amount is None
    assert result.expenses.basis is Basis.UNKNOWN
    assert result.net is None and result.available_to_save is None
    assert result.missing == [Kind.INCOME, Kind.EXPENSE, Kind.COMMITMENT]

    declared = month_summary([], 2026, 12, frozenset(Kind), TODAY)
    assert declared.net == Decimal("0.00")
    assert declared.income.basis is Basis.DECLARED_NONE


def test_last_months_one_off_income_does_not_become_zero_or_carry_over() -> None:
    items = [entry(Kind.INCOME, "50000", Frequency.ONE_OFF, date(2026, 11, 5))]
    assert month_summary(items, 2026, 12, frozenset(), TODAY).income.amount is None
    # having records also overrides an old "I have none" declaration
    assert month_summary(items, 2026, 12, frozenset({Kind.INCOME}), TODAY).income.amount is None


def test_decimal_sums_are_exact() -> None:
    items = [entry(Kind.EXPENSE, "0.10", Frequency.DAILY)]
    assert month_summary(items, 2026, 12, frozenset(), TODAY).expenses.amount == Decimal("3.10")


def test_summary_and_available_to_save() -> None:
    items = [
        entry(Kind.INCOME, "60000"),
        entry(Kind.EXPENSE, "1500", Frequency.WEEKLY),  # 1, 8, 15, 22, 29 Dec
        entry(Kind.COMMITMENT, "10000.50", Frequency.ONE_OFF, date(2026, 12, 20)),
    ]
    result = month_summary(items, 2026, 12, frozenset(), TODAY)
    assert result.expenses.amount == Decimal("7500.00")
    assert result.net == result.available_to_save == Decimal("42499.50")

    short = month_summary([*items, entry(Kind.EXPENSE, "90000")], 2026, 12, frozenset(), TODAY)
    assert short.net == Decimal("-47500.50")
    assert short.available_to_save == Decimal("0.00")


def test_breakdown_and_upcoming() -> None:
    items = [
        entry(Kind.EXPENSE, "100", category="food", frequency=Frequency.ONE_OFF),
        entry(Kind.EXPENSE, "200", category="data", frequency=Frequency.ONE_OFF),
        entry(Kind.COMMITMENT, "5", Frequency.WEEKLY, date(2026, 12, 14)),
    ]
    rows = spending_breakdown(items, date(2026, 12, 1), date(2026, 12, 31))
    assert [(r.category, r.percent) for r in rows] == [
        ("data", Decimal("66.67")),
        ("food", Decimal("33.33")),
    ]
    due = upcoming_commitments(items, TODAY, TODAY + timedelta(days=14))
    assert [o.due for o in due] == [date(2026, 12, 14), date(2026, 12, 21)]


BASE = [
    entry(Kind.EXPENSE, "500", Frequency.DAILY),
    entry(Kind.COMMITMENT, "5000", Frequency.ONE_OFF, date(2026, 12, 20)),
]


def check(
    amount: str,
    entries: list[Entry] = BASE,
    *,
    balance: str | None = "30000",
    as_of: date | None = TODAY,
    buffer: str | None = None,
    declared_none: frozenset[Kind] = frozenset(),
) -> tuple[Verdict, Decimal | None, list[str], list[str]]:
    result = affordability(
        entries,
        balance=None if balance is None else Decimal(balance),
        balance_as_of=as_of,
        amount=Decimal(amount),
        purchase_date=TODAY,
        today=TODAY,
        declared_none=declared_none,
        buffer=None if buffer is None else Decimal(buffer),
    )
    return result.verdict, result.lowest_balance, result.missing, result.warnings


def test_affordability_by_hand() -> None:
    # 31 days of 500 (13 Dec to 12 Jan) = 15,500; plus 5,000; leaves 9,500 before buying.
    assert check("9500")[:2] == (Verdict.AFFORDABLE, Decimal("0.00"))
    assert check("9500.01")[:2] == (Verdict.NOT_AFFORDABLE, Decimal("-0.01"))
    assert check("9000", buffer="1000")[0] is Verdict.TIGHT
    assert check("8500", buffer="1000")[0] is Verdict.AFFORDABLE


def test_affordability_is_unknown_when_inputs_are_missing() -> None:
    assert check("1", balance=None, as_of=None)[2] == ["balance"]
    assert check("1", as_of=TODAY - timedelta(days=31))[2] == ["recent_balance"]
    verdict, lowest, missing, _ = check("1", [])
    assert (verdict, lowest) == (Verdict.UNKNOWN, None)
    assert missing == ["regular_expenses", "commitments"]
    # one-off past spending says nothing about the next month
    past = [entry(Kind.EXPENSE, "1", Frequency.ONE_OFF), BASE[1]]
    assert check("1", past)[2] == ["regular_expenses"]
    assert check("1", [], declared_none=frozenset(Kind))[0] is Verdict.AFFORDABLE


def test_hoped_for_income_is_not_relied_on() -> None:
    salary = entry(Kind.INCOME, "50000", Frequency.ONE_OFF, date(2026, 12, 14))
    verdict, _, _, warnings = check("20000", [*BASE, replace(salary, estimated=True)])
    assert verdict is Verdict.NOT_AFFORDABLE
    assert "better_if_unconfirmed_income_arrives" in warnings
    assert check("20000", [*BASE, replace(salary, outdated=True)])[0] is Verdict.NOT_AFFORDABLE
    # reported income counts, but only from the day it arrives: buying today still dips
    assert check("31000", [*BASE, salary])[0] is Verdict.NOT_AFFORDABLE


def test_same_day_income_is_not_counted_twice() -> None:
    today_income = entry(Kind.INCOME, "99999", Frequency.ONE_OFF, TODAY)
    assert check("9500.01", [*BASE, today_income])[0] is Verdict.NOT_AFFORDABLE


def test_savings_progress() -> None:
    result = savings_progress(Decimal("40000"), Decimal("10000"), TODAY + timedelta(70), TODAY)
    assert (result.percent, result.remaining) == (Decimal("25.00"), Decimal("30000.00"))
    assert result.needed_per_week == Decimal("3000.00")
    third = savings_progress(Decimal("100"), Decimal(0), TODAY + timedelta(21), TODAY)
    assert third.needed_per_week == Decimal("33.34")  # rounds up, never short
    unknown = savings_progress(Decimal("100"), None, TODAY + timedelta(7), TODAY)
    assert unknown.percent is None and unknown.remaining is None
    overdue = savings_progress(Decimal("100"), Decimal("50"), TODAY, TODAY)
    assert overdue.needed_per_week is None
    done = savings_progress(Decimal("100"), Decimal("150"), TODAY, TODAY)
    assert (done.percent, done.needed_per_week) == (Decimal("100.00"), Decimal("0.00"))


def test_past_purchase_date_is_refused() -> None:
    with pytest.raises(ValueError, match="past"):
        affordability(
            [],
            balance=None,
            balance_as_of=None,
            amount=Decimal(1),
            purchase_date=TODAY - timedelta(1),
            today=TODAY,
            declared_none=frozenset(),
            buffer=None,
        )


def test_affordability_supports_configured_horizons() -> None:
    result = affordability(
        BASE,
        balance=Decimal("30000"),
        balance_as_of=TODAY,
        amount=Decimal("500"),
        purchase_date=TODAY,
        today=TODAY,
        declared_none=frozenset(),
        buffer=None,
        horizon_days=90,
    )
    assert result.checked_until == TODAY + timedelta(days=90)


def test_recurring_behaviour_is_conservative() -> None:
    salary = entry(Kind.INCOME, "50000", Frequency.MONTHLY)
    rent = entry(Kind.COMMITMENT, "10000", Frequency.MONTHLY)
    signals = recurring_signals([salary, rent], TODAY)
    assert sum(1 for signal in signals if signal.kind == "recurring") == 2

    irregular = recurring_signals([entry(Kind.INCOME, "50000", Frequency.ONE_OFF)], TODAY)
    assert any(signal.kind == "irregular" and signal.status == "detected" for signal in irregular)


def test_a_commitment_list_says_nothing_about_past_months() -> None:
    later = [entry(Kind.COMMITMENT, "5", Frequency.ONE_OFF, date(2027, 1, 10))]
    assert month_summary(later, 2026, 12, frozenset(), TODAY).commitments.amount == 0
    assert month_summary(later, 2026, 10, frozenset(), TODAY).commitments.amount is None


def test_an_expense_that_starts_after_the_window_does_not_count() -> None:
    far = entry(Kind.EXPENSE, "1", Frequency.DAILY, date(2027, 6, 1))
    assert check("1", [far, BASE[1]])[2] == ["regular_expenses"]
