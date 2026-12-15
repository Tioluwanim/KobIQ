from datetime import datetime
from typing import Any, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.modules.auth.schemas import Name, PhoneNumber, Request
from app.modules.users.models import User
from app.modules.users.permissions import Role


class UserProfile(BaseModel):
    """What a user sees about themselves. Never includes the password hash."""

    id: UUID
    email: str
    first_name: str
    last_name: str
    phone_number: str
    institution: str | None
    study_level: str | None
    financial_aim: str | None
    role: str
    email_verified: bool
    created_at: datetime

    @classmethod
    def of(cls, user: User) -> Self:
        return cls(
            id=user.id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            phone_number=user.phone_number,
            institution=user.institution,
            study_level=user.study_level,
            financial_aim=user.financial_aim,
            role=user.role,
            email_verified=user.email_verified_at is not None,
            created_at=user.created_at,
        )


class ProfileUpdate(Request):
    first_name: Name | None = None
    last_name: Name | None = None
    phone_number: PhoneNumber | None = None
    institution: Name | None = None
    study_level: Name | None = None
    financial_aim: Name | None = None


def mask_email(email: str) -> str:
    local, _, domain = email.partition("@")
    return f"{local[:1]}***@{domain}"


class StaffUserView(BaseModel):
    id: UUID
    email: str
    first_name: str
    last_name: str
    phone_number: str
    role: str
    status: str
    email_verified: bool
    created_at: datetime

    @classmethod
    def of(cls, user: User, *, full_contacts: bool) -> Self:
        return cls(
            id=user.id,
            email=user.email if full_contacts else mask_email(user.email),
            first_name=user.first_name,
            last_name=user.last_name,
            phone_number=user.phone_number if full_contacts else f"*******{user.phone_number[-4:]}",
            role=user.role,
            status=user.status,
            email_verified=user.email_verified_at is not None,
            created_at=user.created_at,
        )


class RoleChange(Request):
    role: Role


class Reason(Request):
    reason: Name


class AuditEntry(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    actor_user_id: UUID | None
    action: str
    target_type: str
    target_id: str
    details: dict[str, Any]
    request_id: str | None
    created_at: datetime
