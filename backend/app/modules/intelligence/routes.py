"""Read-only calculations over the signed-in user's records. Money is returned as strings."""

from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import BaseModel

from app.api.dependencies import SessionDep
from app.core.exceptions import AppError
from app.modules.auth.dependencies import PrincipalDep
from app.modules.auth.schemas import Request
from app.modules.financial_profiles import service as profiles
from app.modules.financial_profiles.domain import Kind
from app.modules.financial_profiles.schemas import Day
from app.modules.intelligence import engine
from app.shared.money import Amount

router = APIRouter(prefix="/finance", tags=["financial intelligence"])


class Summary(BaseModel):
    month: str
    currency: str = "NGN"
    summary: engine.MonthSummary
    spending_by_category: list[engine.CategorySpend]


class Upcoming(BaseModel):
    currency: str = "NGN"
    from_date: date
    to_date: date
    total: str | None
    items: list[engine.Occurrence]


class AffordabilityRequest(Request):
    amount: Amount
    purchase_date: Day | None = None


@router.get("/summary")
async def summary(
    principal: PrincipalDep,
    session: SessionDep,
    month: Annotated[str | None, Query(pattern=r"^20\d\d-(0[1-9]|1[0-2])$")] = None,
) -> Summary:
    month = month or profiles.lagos_today().strftime("%Y-%m")
    year, number = int(month[:4]), int(month[5:])
    entries = await profiles.entries_for(session, principal.user.id)
    preferences = await profiles.get_preferences(session, principal.user.id)
    result = engine.month_summary(
        entries, year, number, frozenset(preferences.declared_none), profiles.lagos_today()
    )
    return Summary(
        month=month,
        summary=result,
        spending_by_category=engine.spending_breakdown(entries, result.first_day, result.last_day),
    )


@router.get("/upcoming")
async def upcoming(
    principal: PrincipalDep,
    session: SessionDep,
    days: Annotated[int, Query(ge=1, le=365)] = 30,
) -> Upcoming:
    today = profiles.lagos_today()
    until = today + timedelta(days=days)
    entries = await profiles.entries_for(session, principal.user.id)
    preferences = await profiles.get_preferences(session, principal.user.id)
    figure = engine.total(
        entries,
        Kind.COMMITMENT,
        today,
        until,
        Kind.COMMITMENT in preferences.declared_none,
        today,
    )
    return Upcoming(
        from_date=today,
        to_date=until,
        total=None if figure.amount is None else str(figure.amount),
        items=engine.upcoming_commitments(entries, today, until),
    )


@router.post("/affordability")
async def affordability(
    data: AffordabilityRequest, principal: PrincipalDep, session: SessionDep
) -> engine.Affordability:
    """A simulation only. Nothing is saved and no money moves."""
    today = profiles.lagos_today()
    purchase_date = data.purchase_date or today
    if not today <= purchase_date <= today + timedelta(days=365):
        raise AppError("purchase_date must be between today and one year from now")
    user_id = principal.user.id
    entries = await profiles.entries_for(session, user_id)
    preferences = await profiles.get_preferences(session, user_id)
    balance = await profiles.latest_balance(session, user_id)
    return engine.affordability(
        entries,
        balance=balance.amount if balance else None,
        balance_as_of=balance.as_of if balance else None,
        amount=data.amount,
        purchase_date=purchase_date,
        today=today,
        declared_none=frozenset(preferences.declared_none),
        buffer=preferences.minimum_buffer,
    )
