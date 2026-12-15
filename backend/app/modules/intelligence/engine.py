"""Deterministic financial arithmetic. No database, web or AI code belongs here.

Rules that hold everywhere:
- Missing information is `None`, never zero.
- "Today" is passed in, so the same inputs always give the same answer.
- When in doubt, assume less money: estimated and outdated income is not relied on.
"""

import calendar
from collections import defaultdict
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_CEILING, Decimal
from enum import StrEnum

from app.modules.financial_profiles.domain import Frequency, Kind
from app.shared.money import ZERO, quantize


class Basis(StrEnum):
    RECORDED = "recorded"
    DECLARED_NONE = "declared_none"
    UNKNOWN = "unknown"


class Verdict(StrEnum):
    AFFORDABLE = "affordable"
    TIGHT = "tight"
    NOT_AFFORDABLE = "not_affordable"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Entry:
    kind: Kind
    name: str
    category: str
    amount: Decimal
    frequency: Frequency
    start: date
    end: date | None = None
    estimated: bool = False
    outdated: bool = False


def add_months(anchor: date, months: int) -> date:
    """Same day of the month, or the last day when the month is shorter."""
    year, month = divmod(anchor.year * 12 + anchor.month - 1 + months, 12)
    day = min(anchor.day, calendar.monthrange(year, month + 1)[1])
    return date(year, month + 1, day)


def occurrences(entry: Entry, first: date, last: date) -> Iterator[date]:
    """Dates on which the entry falls within [first, last]."""
    last = min(last, entry.end) if entry.end else last
    if entry.start > last:
        return
    if entry.frequency is Frequency.ONE_OFF:
        if entry.start >= first:
            yield entry.start
        return
    if entry.frequency in (Frequency.DAILY, Frequency.WEEKLY):
        step = 1 if entry.frequency is Frequency.DAILY else 7
        skipped = max(0, ((first - entry.start).days + step - 1) // step)
        current = entry.start + timedelta(days=skipped * step)
        while current <= last:
            yield current
            current += timedelta(days=step)
        return
    step = 1 if entry.frequency is Frequency.MONTHLY else 12
    gap = (first.year - entry.start.year) * 12 + first.month - entry.start.month
    index = max(0, gap // step - 1)
    while True:
        # Always count from the start date, so the 31st does not drift to the 28th.
        current = add_months(entry.start, index * step)
        if current > last:
            return
        if current >= first:
            yield current
        index += 1


@dataclass(frozen=True)
class Figure:
    amount: Decimal | None
    basis: Basis
    includes_estimates: bool = False
    includes_outdated: bool = False


def total(
    entries: Sequence[Entry],
    kind: Kind,
    first: date,
    last: date,
    declared_none: bool,
    today: date,
) -> Figure:
    of_kind = [e for e in entries if e.kind is kind]
    hits = [(e, sum(1 for _ in occurrences(e, first, last))) for e in of_kind]
    hits = [(e, n) for e, n in hits if n]
    if hits:
        return Figure(
            quantize(sum((e.amount * n for e, n in hits), ZERO)),
            Basis.RECORDED,
            any(e.estimated for e, _ in hits),
            any(e.outdated for e, _ in hits),
        )
    if not of_kind and declared_none:
        return Figure(ZERO, Basis.DECLARED_NONE)
    # Commitments are dated obligations: looking ahead, a known list with nothing due means
    # nothing due. It says nothing about a past period.
    if kind is Kind.COMMITMENT and of_kind and last >= today:
        return Figure(ZERO, Basis.RECORDED)
    return Figure(None, Basis.UNKNOWN)


@dataclass(frozen=True)
class CategorySpend:
    category: str
    amount: Decimal
    percent: Decimal


def spending_breakdown(entries: Sequence[Entry], first: date, last: date) -> list[CategorySpend]:
    sums: defaultdict[str, Decimal] = defaultdict(lambda: ZERO)
    for entry in entries:
        if entry.kind is Kind.EXPENSE:
            count = sum(1 for _ in occurrences(entry, first, last))
            if count:
                sums[entry.category] += entry.amount * count
    whole = sum(sums.values(), ZERO)
    return [
        CategorySpend(name, quantize(value), quantize(value * 100 / whole))
        for name, value in sorted(sums.items(), key=lambda item: (-item[1], item[0]))
    ]


@dataclass(frozen=True)
class MonthSummary:
    first_day: date
    last_day: date
    income: Figure
    expenses: Figure
    commitments: Figure
    net: Decimal | None
    available_to_save: Decimal | None
    missing: list[Kind]


def month_summary(
    entries: Sequence[Entry],
    year: int,
    month: int,
    declared_none: frozenset[Kind],
    today: date,
) -> MonthSummary:
    first = date(year, month, 1)
    last = date(year, month, calendar.monthrange(year, month)[1])
    income, expenses, commitments = (
        total(entries, kind, first, last, kind in declared_none, today)
        for kind in (Kind.INCOME, Kind.EXPENSE, Kind.COMMITMENT)
    )
    missing = [
        kind
        for kind, figure in zip(Kind, (income, expenses, commitments), strict=True)
        if figure.amount is None
    ]
    net = None
    if income.amount is not None and expenses.amount is not None and commitments.amount is not None:
        net = quantize(income.amount - expenses.amount - commitments.amount)
    available = None if net is None else max(net, ZERO)
    return MonthSummary(first, last, income, expenses, commitments, net, available, missing)


@dataclass(frozen=True)
class Occurrence:
    due: date
    name: str
    category: str
    amount: Decimal
    estimated: bool
    outdated: bool


def upcoming_commitments(entries: Sequence[Entry], first: date, last: date) -> list[Occurrence]:
    found = [
        Occurrence(day, e.name, e.category, e.amount, e.estimated, e.outdated)
        for e in entries
        if e.kind is Kind.COMMITMENT
        for day in occurrences(e, first, last)
    ]
    return sorted(found, key=lambda o: (o.due, o.name))


BALANCE_WARN_DAYS = 7
BALANCE_EXPIRY_DAYS = 30
HORIZON_DAYS = 30


@dataclass(frozen=True)
class Affordability:
    verdict: Verdict
    lowest_balance: Decimal | None
    lowest_on: date | None
    checked_until: date
    buffer: Decimal | None
    missing: list[str]
    warnings: list[str]


def _lowest(
    start_balance: Decimal,
    entries: Sequence[Entry],
    as_of: date,
    purchase: Decimal,
    purchase_date: date,
    until: date,
) -> tuple[Decimal, date]:
    """Lowest end-of-day balance from the purchase date to the end of the horizon."""
    change: defaultdict[date, Decimal] = defaultdict(lambda: ZERO)
    for entry in entries:
        if entry.kind is Kind.INCOME:
            # The balance may already include today's income, so start the day after.
            for day in occurrences(entry, as_of + timedelta(days=1), until):
                change[day] += entry.amount
        else:
            # It may not yet reflect today's payments, so those are still taken off.
            for day in occurrences(entry, as_of, until):
                change[day] -= entry.amount
    change[purchase_date] -= purchase

    balance = start_balance
    lowest: tuple[Decimal, date] | None = None
    day = as_of
    while day <= until:
        balance += change.get(day, ZERO)
        if day >= purchase_date and (lowest is None or balance < lowest[0]):
            lowest = (balance, day)
        day += timedelta(days=1)
    assert lowest is not None  # noqa: S101 - purchase_date lies within the walked range
    return quantize(lowest[0]), lowest[1]


def _verdict(lowest: Decimal, buffer: Decimal | None) -> Verdict:
    if lowest < 0:
        return Verdict.NOT_AFFORDABLE
    if buffer is not None and lowest < buffer:
        return Verdict.TIGHT
    return Verdict.AFFORDABLE


def affordability(
    entries: Sequence[Entry],
    *,
    balance: Decimal | None,
    balance_as_of: date | None,
    amount: Decimal,
    purchase_date: date,
    today: date,
    declared_none: frozenset[Kind],
    buffer: Decimal | None,
    horizon_days: int = HORIZON_DAYS,
) -> Affordability:
    """Would paying `amount` leave enough for the following horizon?"""
    if purchase_date < today:
        raise ValueError("purchase_date cannot be in the past")
    if horizon_days < 1:
        raise ValueError("horizon_days must be at least 1")
    until = purchase_date + timedelta(days=horizon_days)
    missing: list[str] = []
    warnings: list[str] = []

    if balance is None or balance_as_of is None:
        missing.append("balance")
    elif (today - balance_as_of).days > BALANCE_EXPIRY_DAYS:
        missing.append("recent_balance")
    elif (today - balance_as_of).days > BALANCE_WARN_DAYS:
        warnings.append("balance_is_old")

    recurring_expense = any(
        e.kind is Kind.EXPENSE
        and e.frequency is not Frequency.ONE_OFF
        and any(occurrences(e, today, until))
        for e in entries
    )
    has_expense = any(e.kind is Kind.EXPENSE for e in entries)
    if not recurring_expense and not (Kind.EXPENSE in declared_none and not has_expense):
        missing.append("regular_expenses")
    if Kind.COMMITMENT not in declared_none and not any(e.kind is Kind.COMMITMENT for e in entries):
        missing.append("commitments")

    if missing or balance is None or balance_as_of is None:
        return Affordability(Verdict.UNKNOWN, None, None, until, buffer, missing, warnings)

    firm = [e for e in entries if not (e.kind is Kind.INCOME and (e.estimated or e.outdated))]
    lowest, lowest_on = _lowest(balance, firm, balance_as_of, amount, purchase_date, until)
    verdict = _verdict(lowest, buffer)

    if len(firm) != len(entries):
        hoped, _ = _lowest(balance, entries, balance_as_of, amount, purchase_date, until)
        if _verdict(hoped, buffer) is not verdict:
            warnings.append("better_if_unconfirmed_income_arrives")
    if any(e.estimated for e in firm):
        warnings.append("includes_estimated_costs")
    if any(e.outdated for e in entries):
        warnings.append("some_records_need_updating")
    return Affordability(verdict, lowest, lowest_on, until, buffer, missing, warnings)


@dataclass(frozen=True)
class SavingsProgress:
    saved: Decimal | None
    remaining: Decimal | None
    percent: Decimal | None
    days_left: int
    needed_per_week: Decimal | None


def savings_progress(
    target: Decimal, saved: Decimal | None, target_date: date, today: date
) -> SavingsProgress:
    days_left = max((target_date - today).days, 0)
    if saved is None:
        return SavingsProgress(None, None, None, days_left, None)
    remaining = max(target - saved, ZERO)
    percent = quantize(min(saved * 100 / target, Decimal(100)))
    needed = None
    if remaining == 0:
        needed = ZERO
    elif days_left:
        # Round up, so following the figure never leaves the goal short.
        weeks = max(Decimal(days_left) / 7, Decimal(1))
        needed = (remaining / weeks).quantize(Decimal("0.01"), rounding=ROUND_CEILING)
    return SavingsProgress(quantize(saved), quantize(remaining), percent, days_left, needed)
