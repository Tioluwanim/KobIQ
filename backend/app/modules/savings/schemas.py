from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, model_validator

from app.modules.auth.schemas import Name, Request
from app.modules.financial_profiles.schemas import Day
from app.modules.savings.domain import Cadence
from app.shared.money import Amount


class PlanCreate(Request):
    name: Name
    target_amount: Amount
    target_date: Day
    planned_amount: Amount | None = None
    cadence: Cadence | None = None
    start_date: Day | None = None

    @model_validator(mode="after")
    def schedule_is_complete(self) -> "PlanCreate":
        if (self.planned_amount is None) != (self.cadence is None):
            raise ValueError("Send planned_amount and cadence together, or neither")
        return self


class PlanUpdate(Request):
    """Only the fields sent change. Send both schedule fields as null to remove it."""

    name: Name | None = None
    target_amount: Amount | None = None
    target_date: Day | None = None
    planned_amount: Amount | None = None
    cadence: Cadence | None = None


class ContributionCreate(Request):
    amount: Amount
    contributed_on: Day | None = None
    note: Name | None = None


class Progress(BaseModel):
    """Money is as recorded in KobIQ. None of it is held by KobIQ."""

    reported: str
    payment_confirmed: str
    total_recorded: str
    held_by_partner: None = None  # no licensed savings partner exists
    remaining: str
    percent_recorded: str
    percent_confirmed: str
    days_left: int
    needed_per_week: str | None
    expected_by_now: str | None
    behind_by: str | None
    projected_completion: date | None


class PlanView(BaseModel):
    id: UUID
    name: str
    status: str
    currency: str = "NGN"
    target_amount: str
    target_date: date
    planned_amount: str | None
    cadence: str | None
    schedule_from: date
    created_at: datetime
    progress: Progress


class ContributionView(BaseModel):
    id: UUID
    plan_id: UUID
    amount: str
    currency: str = "NGN"
    contributed_on: date
    evidence: str
    note: str | None
    voided: bool
    created_at: datetime


class Overview(BaseModel):
    currency: str = "NGN"
    month: str
    active_plans: int
    planned_this_month: str
    available_to_save: str | None
    plan_fits: bool | None
