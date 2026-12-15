from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AfterValidator, BaseModel, Field, StringConstraints, model_validator

from app.modules.auth.schemas import Name, Request
from app.modules.financial_profiles.domain import Frequency, Kind
from app.shared.money import Amount, NonNegativeAmount

# Clients can only say a figure is their own report or a guess. Verified is set by the server.
ClientStatus = Literal["USER_REPORTED", "ESTIMATED"]


def _sane_date(value: date) -> date:
    if not date(2000, 1, 1) <= value <= date(2100, 12, 31):
        raise ValueError("Date is out of range")
    return value


Day = Annotated[date, AfterValidator(_sane_date)]
Category = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_lower=True, pattern=r"^[A-Za-z][A-Za-z _-]{0,31}$"),
]


class RecordCreate(Request):
    kind: Kind
    name: Name
    category: Category
    amount: Amount
    frequency: Frequency
    start_date: Day
    end_date: Day | None = None
    verification_status: ClientStatus = "USER_REPORTED"

    @model_validator(mode="after")
    def dates_make_sense(self) -> "RecordCreate":
        if self.end_date is not None:
            if self.frequency is Frequency.ONE_OFF:
                raise ValueError("A one-off record has no end date")
            if self.end_date < self.start_date:
                raise ValueError("end_date must not be before start_date")
        return self


class RecordUpdate(Request):
    """Only the fields sent are changed. Send `"end_date": null` to remove an end date."""

    name: Name | None = None
    category: Category | None = None
    amount: Amount | None = None
    frequency: Frequency | None = None
    start_date: Day | None = None
    end_date: Day | None = None
    verification_status: ClientStatus | None = None


class RecordView(BaseModel):
    id: UUID
    kind: str
    name: str
    category: str
    amount: str
    currency: str
    frequency: str
    start_date: date
    end_date: date | None
    source: str
    verification_status: str
    confirmed_at: datetime


class BalanceCreate(Request):
    amount: NonNegativeAmount
    as_of: Day | None = Field(default=None, description="Defaults to today in Lagos")
    verification_status: ClientStatus = "USER_REPORTED"


class BalanceView(BaseModel):
    amount: str
    currency: str = "NGN"
    as_of: date
    source: str
    verification_status: str


class Preferences(Request):
    minimum_buffer: NonNegativeAmount | None = None
    declared_none: list[Kind] = Field(default_factory=list, max_length=3)
