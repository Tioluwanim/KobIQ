from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Opportunity(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "opportunities"
    __table_args__ = (
        CheckConstraint(
            "category IN ('campus_deal', 'affordable_service', 'group_purchase', "
            "'student_earning', 'scholarship_grant', 'student_business', 'verified_vendor')",
            name="category_valid",
        ),
        CheckConstraint(
            "status IN ('PENDING_REVIEW', 'PUBLISHED', 'REJECTED', 'REMOVED', 'WITHDRAWN')",
            name="status_valid",
        ),
        CheckConstraint("closes_on >= opens_on", name="dates_ordered"),
        CheckConstraint("fee_amount > 0", name="fee_positive"),
        CheckConstraint(
            "organiser_verified = (verification_note IS NOT NULL)", name="verification_explained"
        ),
        CheckConstraint(
            "status <> 'PUBLISHED' OR category <> 'verified_vendor' OR organiser_verified",
            name="vendor_verified",
        ),
        Index("ix_opportunities_status_category", "status", "category"),
    )

    submitted_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    category: Mapped[str] = mapped_column(String(32))
    title: Mapped[str] = mapped_column(String(150))
    organiser: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text)
    eligibility: Mapped[str] = mapped_column(Text)
    participation_instructions: Mapped[str] = mapped_column(Text)
    opens_on: Mapped[date | None] = mapped_column(Date)
    closes_on: Mapped[date | None] = mapped_column(Date)
    fee_amount: Mapped[Decimal | None] = mapped_column(Numeric(11, 2))
    financial_requirements: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), default="PENDING_REVIEW")
    # Rises with every change, so a moderator approves exactly what they read.
    version: Mapped[int] = mapped_column(Integer, default=1)
    organiser_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    verification_note: Mapped[str | None] = mapped_column(Text)
    moderation_note: Mapped[str | None] = mapped_column(Text)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class OpportunityReport(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "opportunity_reports"
    __table_args__ = (
        CheckConstraint(
            "reason IN ('scam', 'misleading', 'offensive', 'unavailable', 'other')",
            name="reason_valid",
        ),
        CheckConstraint("status IN ('OPEN', 'DISMISSED', 'ACTIONED')", name="status_valid"),
        # One open report per person per listing.
        Index(
            "uq_opportunity_reports_open",
            "opportunity_id",
            "reporter_id",
            unique=True,
            postgresql_where=text("status = 'OPEN'"),
        ),
    )

    opportunity_id: Mapped[UUID] = mapped_column(
        ForeignKey("opportunities.id", ondelete="CASCADE"), index=True
    )
    reporter_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    opportunity_version: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str] = mapped_column(String(16))
    details: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), default="OPEN")
    resolved_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp()
    )
