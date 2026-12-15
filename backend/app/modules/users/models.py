from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.modules.users.permissions import Role

ACTIVE = "active"
SUSPENDED = "suspended"


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("email = lower(email)", name="email_lowercase"),
        CheckConstraint("role IN ('student', 'support', 'admin')", name="role_valid"),
        CheckConstraint("status IN ('active', 'suspended')", name="status_valid"),
    )

    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    first_name: Mapped[str] = mapped_column(String(100))
    last_name: Mapped[str] = mapped_column(String(100))
    # E.164. Not unique: it is unverified, so it must not block or identify anyone.
    phone_number: Mapped[str] = mapped_column(String(16))
    institution: Mapped[str | None] = mapped_column(String(160), nullable=True)
    study_level: Mapped[str | None] = mapped_column(String(40), nullable=True)
    financial_aim: Mapped[str | None] = mapped_column(String(160), nullable=True)
    role: Mapped[str] = mapped_column(String(16), default=Role.STUDENT.value)
    status: Mapped[str] = mapped_column(String(16), default=ACTIVE)
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
