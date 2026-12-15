"""Who is calling, and may they? Role and status are read from the database every time."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select

from app.api.dependencies import SessionDep, SettingsDep
from app.core.exceptions import AuthenticationError, PermissionDeniedError
from app.core.security import decode_access_token
from app.modules.auth.models import AuthSession
from app.modules.users.models import ACTIVE, User
from app.modules.users.permissions import Permission, has_permission

_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class Principal:
    user: User
    session_id: UUID


async def get_principal(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    session: SessionDep,
    settings: SettingsDep,
) -> Principal:
    if credentials is None:
        raise AuthenticationError()
    claims = decode_access_token(credentials.credentials, settings.jwt_secret.get_secret_value())
    if claims is None:
        raise AuthenticationError("Invalid or expired access token")
    user = await session.scalar(
        select(User)
        .join(AuthSession, AuthSession.user_id == User.id)
        .where(
            User.id == claims.user_id,
            User.status == ACTIVE,
            AuthSession.id == claims.session_id,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > datetime.now(UTC),
        )
    )
    if user is None:
        raise AuthenticationError("Invalid or expired access token")
    return Principal(user, claims.session_id)


PrincipalDep = Annotated[Principal, Depends(get_principal)]


def require(permission: Permission) -> Callable[[Principal], Awaitable[Principal]]:
    async def check(principal: PrincipalDep) -> Principal:
        if not has_permission(principal.user.role, permission):
            raise PermissionDeniedError("You do not have permission to do this")
        # Staff powers need a proven email address.
        if principal.user.email_verified_at is None:
            raise PermissionDeniedError("Verify your email address first")
        return principal

    return check
