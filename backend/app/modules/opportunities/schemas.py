from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.modules.auth.schemas import Name, Request
from app.modules.financial_profiles.schemas import Day
from app.modules.opportunities.domain import Category, ReportReason
from app.shared.money import Amount


def _clean_text(value: str) -> str:
    value = value.replace("\r\n", "\n").strip()
    if not value or not all(c.isprintable() or c in "\n\t" for c in value):
        raise ValueError("Must be plain text")
    return value


LongText = Annotated[str, StringConstraints(max_length=5000), AfterValidator(_clean_text)]
MediumText = Annotated[str, StringConstraints(max_length=2000), AfterValidator(_clean_text)]
ShortText = Annotated[str, StringConstraints(max_length=500), AfterValidator(_clean_text)]
Title = Annotated[str, StringConstraints(max_length=150), AfterValidator(_clean_text)]


class OpportunityCreate(Request):
    category: Category
    title: Title
    organiser: Name
    description: LongText
    eligibility: MediumText
    participation_instructions: MediumText
    opens_on: Day | None = None
    closes_on: Day | None = None
    fee_amount: Amount | None = None
    financial_requirements: ShortText | None = None


class OpportunityUpdate(Request):
    """Only the fields sent change. Any change sends the listing back for review."""

    category: Category | None = None
    title: Title | None = None
    organiser: Name | None = None
    description: LongText | None = None
    eligibility: MediumText | None = None
    participation_instructions: MediumText | None = None
    opens_on: Day | None = None
    closes_on: Day | None = None
    fee_amount: Amount | None = None
    financial_requirements: ShortText | None = None


class ReportCreate(Request):
    reason: ReportReason
    details: ShortText | None = None


class Approve(Request):
    version: int = Field(ge=1, description="The version you reviewed")
    organiser_verified: bool = False
    verification_note: ShortText | None = Field(
        default=None, description="What was checked. Shown to students."
    )


class Reject(Request):
    version: int = Field(ge=1)
    reason: ShortText


class Remove(Request):
    reason: ShortText


class Resolve(Request):
    action: Literal["dismiss", "remove"]
    reason: ShortText


class PublicOpportunity(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    category: str
    title: str
    organiser: str
    description: str
    eligibility: str
    participation_instructions: str
    opens_on: date | None
    closes_on: date | None
    fee_amount: str | None
    currency: str = "NGN"
    financial_requirements: str | None
    organiser_verified: bool
    verification_note: str | None
    is_open: bool
    published_at: datetime | None
    notice: str = (
        "KobIQ does not handle or guarantee payments to organisers. "
        "Check before you send money or personal details."
    )


class OwnOpportunity(PublicOpportunity):
    status: str
    version: int
    moderation_note: str | None


class StaffOpportunity(OwnOpportunity):
    submitted_by: UUID
    open_reports: int


class ReportView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    opportunity_id: UUID
    opportunity_version: int
    reason: str
    details: str | None
    status: str
    created_at: datetime


class Received(BaseModel):
    message: str = "Thank you. A moderator will look at it."
