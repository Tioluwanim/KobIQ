"""Authentication use cases. Each public function owns its transaction."""

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security
from app.core.config import Settings
from app.core.exceptions import AppError, AuthenticationError, ConflictError, PermissionDeniedError
from app.modules.audit import service as audit
from app.modules.auth.firebase import verify_id_token
from app.modules.auth.models import (
    RESET_PASSWORD,
    VERIFY_EMAIL,
    AuthSession,
    ExternalIdentity,
    OneTimeToken,
    RefreshToken,
)
from app.modules.auth.schemas import RegisterRequest, TokenPair
from app.modules.notifications.email import Email
from app.modules.users.models import ACTIVE, User

logger = logging.getLogger(__name__)

_TOKEN_TTL = {VERIFY_EMAIL: timedelta(hours=24), RESET_PASSWORD: timedelta(minutes=30)}
# One message for wrong password, unknown account and unverified account, so that signing up
# with someone's address and then trying to log in reveals nothing.
_BAD_LOGIN = "Incorrect email or password, or the email is not verified yet"
_BAD_LINK = "This link is invalid or has expired"
_dummy_hash: str | None = None


def _now() -> datetime:
    return datetime.now(UTC)


async def _user_by_email(session: AsyncSession, email: str) -> User | None:
    result: User | None = await session.scalar(select(User).where(User.email == email))
    return result


async def _lock(session: AsyncSession, user: User) -> None:
    """Re-read the row and hold it until commit.

    Every change to a password, verification state or link takes this lock first, so
    those operations run one at a time for each user.
    """
    await session.refresh(user, with_for_update=True)


async def _issue_one_time_token(session: AsyncSession, user: User, purpose: str) -> str:
    """The caller must hold the user lock (or have just inserted the user)."""
    # A new link replaces any earlier unused one.
    await session.execute(
        update(OneTimeToken)
        .where(
            OneTimeToken.user_id == user.id,
            OneTimeToken.purpose == purpose,
            OneTimeToken.used_at.is_(None),
        )
        .values(used_at=_now())
    )
    token = security.new_opaque_token()
    session.add(
        OneTimeToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=security.token_digest(token),
            expires_at=_now() + _TOKEN_TTL[purpose],
        )
    )
    return token


def _link_email(settings: Settings, user: User, purpose: str, token: str) -> Email:
    path, subject, action = (
        ("verify-email", "Verify your KobIQ email", "verify your email (valid 24 hours)")
        if purpose == VERIFY_EMAIL
        else ("reset-password", "Reset your KobIQ password", "set a new password (30 minutes)")
    )
    # The fragment keeps the token out of web server logs and Referer headers.
    link = f"{settings.frontend_base_url.rstrip('/')}/{path}#token={token}"
    body = (
        f"Hello,\n\nOpen this link to {action}:\n{link}\n\n"
        "If you did not ask for this, ignore this message."
    )
    return Email(to=user.email, subject=subject, body=body)


async def register(session: AsyncSession, settings: Settings, data: RegisterRequest) -> Email:
    """Returns the email to send. The caller's response is the same either way.

    An unverified sign-up proves nothing about who owns the address, so a new sign-up
    replaces it. Only someone with both the mailbox and the password can verify it.
    """
    password_hash = await security.hash_password(data.password)  # same cost on every path
    already = Email(
        to=data.email,
        subject="You already have a KobIQ account",
        body="Someone tried to sign up with this email. If it was you, log in or reset "
        "your password. Otherwise ignore this message.",
    )
    user = await _user_by_email(session, data.email)
    if user is None:
        user = User(email=data.email)
        session.add(user)
    else:
        await _lock(session, user)
        if user.email_verified_at is not None or user.status != ACTIVE:
            return already
    user.password_hash = password_hash
    user.first_name = data.first_name
    user.last_name = data.last_name
    user.phone_number = data.phone_number
    try:
        await session.flush()
    except IntegrityError:  # lost a race with an identical registration
        await session.rollback()
        return already
    token = await _issue_one_time_token(session, user, VERIFY_EMAIL)
    await session.commit()
    return _link_email(settings, user, VERIFY_EMAIL, token)


async def request_email(
    session: AsyncSession, settings: Settings, email: str, purpose: str
) -> Email | None:
    user = await _user_by_email(session, email)
    if user is None:
        return None
    await _lock(session, user)
    if user.status != ACTIVE:
        return None
    verified = user.email_verified_at is not None
    if purpose == VERIFY_EMAIL and verified:
        return None
    if purpose == RESET_PASSWORD and not verified:
        # Resetting would hand the owner a profile that someone else may have typed in.
        return Email(
            to=user.email,
            subject="Finish signing up for KobIQ",
            body="This email address was never verified. Sign up again to set your "
            "details and password. If you did not ask for this, ignore this message.",
        )
    token = await _issue_one_time_token(session, user, purpose)
    await session.commit()
    return _link_email(settings, user, purpose, token)


async def _claim(session: AsyncSession, token: str, purpose: str) -> tuple[User, OneTimeToken]:
    """Find a live token and lock its user. The token is not yet spent."""
    digest = security.token_digest(token)
    live = select(OneTimeToken).where(
        OneTimeToken.token_hash == digest,
        OneTimeToken.purpose == purpose,
        OneTimeToken.used_at.is_(None),
        OneTimeToken.expires_at > _now(),
    )
    found: OneTimeToken | None = await session.scalar(live)
    user = await session.get(User, found.user_id) if found else None
    if user is None:
        raise AppError(_BAD_LINK)
    await _lock(session, user)
    # Check again now that nothing else can change it.
    found = await session.scalar(live.execution_options(populate_existing=True))
    if found is None or user.status != ACTIVE:
        raise AppError(_BAD_LINK)
    return user, found


async def verify_email(session: AsyncSession, token: str, password: str) -> None:
    user, link = await _claim(session, token, VERIFY_EMAIL)
    if not await security.verify_password(user.password_hash, password):
        raise AppError("That password does not match this sign-up. Sign up again to start over.")
    link.used_at = _now()
    user.email_verified_at = user.email_verified_at or _now()
    audit.record(
        session, actor_id=user.id, action="email.verified", target_type="user", target_id=user.id
    )
    await session.commit()


async def revoke_sessions(
    session: AsyncSession, user_id: UUID, reason: str, *, keep: UUID | None = None
) -> None:
    """Does not commit; used inside larger transactions."""
    statement = update(AuthSession).where(
        AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None)
    )
    if keep:
        statement = statement.where(AuthSession.id != keep)
    await session.execute(statement.values(revoked_at=_now(), revoked_reason=reason))


async def reset_password(session: AsyncSession, token: str, new_password: str) -> None:
    password_hash = await security.hash_password(new_password)
    user, link = await _claim(session, token, RESET_PASSWORD)
    link.used_at = _now()
    user.password_hash = password_hash
    await revoke_sessions(session, user.id, "password_reset")
    audit.record(
        session, actor_id=user.id, action="password.reset", target_type="user", target_id=user.id
    )
    await session.commit()


async def session_is_live(session: AsyncSession, session_id: UUID) -> bool:
    found = await session.scalar(
        select(AuthSession.id).where(
            AuthSession.id == session_id,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > _now(),
        )
    )
    return found is not None


async def change_password(
    session: AsyncSession, user: User, session_id: UUID, current: str, new: str
) -> None:
    # Lock before checking: a reset or suspension may have finished since the request began.
    await _lock(session, user)
    if user.status != ACTIVE or not await session_is_live(session, session_id):
        raise AuthenticationError("Session expired. Log in again.")
    if not await security.verify_password(user.password_hash, current):
        raise PermissionDeniedError("Current password is incorrect")
    user.password_hash = await security.hash_password(new)
    await revoke_sessions(session, user.id, "password_changed", keep=session_id)
    # Any outstanding reset link dies with the old password.
    await session.execute(
        update(OneTimeToken)
        .where(
            OneTimeToken.user_id == user.id,
            OneTimeToken.purpose == RESET_PASSWORD,
            OneTimeToken.used_at.is_(None),
        )
        .values(used_at=_now())
    )
    audit.record(
        session, actor_id=user.id, action="password.changed", target_type="user", target_id=user.id
    )
    await session.commit()


async def logout_all(session: AsyncSession, user_id: UUID) -> None:
    # User row first, then sessions: the same order as every other path, or they can deadlock.
    await session.execute(select(User.id).where(User.id == user_id).with_for_update())
    await revoke_sessions(session, user_id, "logout_all")
    audit.record(
        session, actor_id=user_id, action="sessions.revoked", target_type="user", target_id=user_id
    )
    await session.commit()


def _token_pair(
    session: AsyncSession, settings: Settings, user_id: UUID, session_id: UUID
) -> TokenPair:
    refresh = security.new_opaque_token()
    session.add(RefreshToken(session_id=session_id, token_hash=security.token_digest(refresh)))
    ttl = timedelta(minutes=settings.access_token_ttl_minutes)
    return TokenPair(
        access_token=security.create_access_token(
            user_id, session_id, settings.jwt_secret.get_secret_value(), ttl
        ),
        refresh_token=refresh,
        expires_in=int(ttl.total_seconds()),
    )


async def firebase_login(session: AsyncSession, settings: Settings, id_token: str) -> TokenPair:
    """Exchange a verified Firebase identity for a normal KobIQ session."""
    try:
        claims = verify_id_token(
            id_token,
            settings.firebase_project_id,
            settings.firebase_credentials_file,
        )
    except Exception as exc:
        logger.info("firebase verification failed", extra={"error_type": type(exc).__name__})
        raise AuthenticationError("Firebase identity could not be verified") from exc

    subject = str(claims.get("sub") or "")
    email = str(claims.get("email") or "").lower()
    if not subject or not email:
        raise AuthenticationError("Firebase identity could not be verified")

    identity = await session.scalar(
        select(ExternalIdentity).where(
            ExternalIdentity.provider == "firebase",
            ExternalIdentity.subject == subject,
        )
    )
    if identity:
        user = await session.get(User, identity.user_id)
        if user is None:
            raise AuthenticationError("Firebase identity is not linked to an account")
        identity.email = email
    else:
        user = await _user_by_email(session, email)
        if user is not None:
            raise ConflictError(
                "This email already belongs to a KobIQ account. Link it through account settings."
            )
        display_name = str(claims.get("name") or "Google User").strip()
        parts = display_name.split(maxsplit=1)
        first_name = parts[0][:100] or "Google"
        last_name = parts[1][:100] if len(parts) > 1 else "User"
        password_hash = await security.hash_password(security.new_opaque_token())
        user = User(
            email=email,
            password_hash=password_hash,
            first_name=first_name,
            last_name=last_name,
            phone_number="",
            status=ACTIVE,
            email_verified_at=_now(),
        )
        session.add(user)
        await session.flush()
        session.add(
            ExternalIdentity(user_id=user.id, provider="firebase", subject=subject, email=email)
        )

    await _lock(session, user)
    if user.status != ACTIVE:
        raise PermissionDeniedError("This account is suspended. Contact support.")

    auth_session = AuthSession(
        user_id=user.id,
        expires_at=_now() + timedelta(days=settings.refresh_token_ttl_days),
    )
    session.add(auth_session)
    await session.flush()
    pair = _token_pair(session, settings, user.id, auth_session.id)
    audit.record(
        session,
        actor_id=user.id,
        action="login.firebase_succeeded",
        target_type="user",
        target_id=user.id,
    )
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise ConflictError("This Firebase identity is already linked") from exc
    return pair


async def link_firebase(
    session: AsyncSession, settings: Settings, user: User, id_token: str
) -> None:
    """Link a verified Firebase identity to the already authenticated account."""
    try:
        claims = verify_id_token(
            id_token,
            settings.firebase_project_id,
            settings.firebase_credentials_file,
        )
    except Exception as exc:
        logger.info("firebase verification failed", extra={"error_type": type(exc).__name__})
        raise AuthenticationError("Firebase identity could not be verified") from exc

    subject = str(claims.get("sub") or "")
    email = str(claims.get("email") or "").lower()
    if not subject or not email:
        raise AuthenticationError("Firebase identity could not be verified")
    if email != user.email.lower():
        raise ConflictError("The Google identity must use this KobIQ account's email address")

    existing = await session.scalar(
        select(ExternalIdentity).where(
            ExternalIdentity.provider == "firebase",
            ExternalIdentity.subject == subject,
        )
    )
    if existing:
        if existing.user_id == user.id:
            return
        raise ConflictError("This Google identity is already linked to another account")

    session.add(
        ExternalIdentity(
            user_id=user.id,
            provider="firebase",
            subject=subject,
            email=email,
        )
    )
    audit.record(
        session,
        actor_id=user.id,
        action="identity.firebase_linked",
        target_type="user",
        target_id=user.id,
    )
    await session.commit()


async def login(session: AsyncSession, settings: Settings, email: str, password: str) -> TokenPair:
    global _dummy_hash
    user = await _user_by_email(session, email)
    if user is None:
        # Spend the same time as a real check so response times do not reveal accounts.
        _dummy_hash = _dummy_hash or await security.hash_password(security.new_opaque_token())
        await security.verify_password(_dummy_hash, password)
        logger.info("login failed")
        raise AuthenticationError(_BAD_LOGIN)
    if not await security.verify_password(user.password_hash, password):
        logger.info("login failed")
        raise AuthenticationError(_BAD_LOGIN)
    # Re-read under a lock: a concurrent reset or suspension must not be outrun.
    checked_hash = user.password_hash
    await _lock(session, user)
    if user.password_hash != checked_hash or user.email_verified_at is None:
        raise AuthenticationError(_BAD_LOGIN)
    if user.status != ACTIVE:
        raise PermissionDeniedError("This account is suspended. Contact support.")
    auth_session = AuthSession(
        user_id=user.id, expires_at=_now() + timedelta(days=settings.refresh_token_ttl_days)
    )
    session.add(auth_session)
    await session.flush()
    pair = _token_pair(session, settings, user.id, auth_session.id)
    audit.record(
        session, actor_id=user.id, action="login.succeeded", target_type="user", target_id=user.id
    )
    await session.commit()
    return pair


@dataclass(frozen=True)
class _Found:
    token: RefreshToken
    auth_session: AuthSession


async def _lock_refresh(session: AsyncSession, raw: str) -> _Found | None:
    row = (
        await session.execute(
            select(RefreshToken, AuthSession)
            .join(AuthSession, AuthSession.id == RefreshToken.session_id)
            .where(RefreshToken.token_hash == security.token_digest(raw))
            .with_for_update()
        )
    ).first()
    return _Found(row[0], row[1]) if row else None


async def refresh(session: AsyncSession, settings: Settings, raw: str) -> TokenPair:
    """Rotate a refresh token. Presenting a used one means it leaked: kill the session."""
    invalid = AuthenticationError("Session expired. Log in again.")
    found = await _lock_refresh(session, raw)
    if found is None:
        raise invalid
    auth_session = found.auth_session
    if auth_session.revoked_at is not None or auth_session.expires_at <= _now():
        raise invalid
    if found.token.used_at is not None:
        auth_session.revoked_at = _now()
        auth_session.revoked_reason = "refresh_reuse"
        audit.record(
            session,
            actor_id=None,
            action="session.refresh_reuse_detected",
            target_type="user",
            target_id=auth_session.user_id,
        )
        await session.commit()  # must persist even though the request fails
        logger.warning("refresh token reuse", extra={"user_id": str(auth_session.user_id)})
        raise invalid
    user = await session.get(User, auth_session.user_id)
    if user is None or user.status != ACTIVE:
        raise invalid
    found.token.used_at = _now()
    pair = _token_pair(session, settings, user.id, auth_session.id)
    await session.commit()
    return pair


async def logout(session: AsyncSession, raw: str) -> None:
    """Idempotent: an unknown token is not an error."""
    found = await _lock_refresh(session, raw)
    if found and found.auth_session.revoked_at is None:
        found.auth_session.revoked_at = _now()
        found.auth_session.revoked_reason = "logout"
        await session.commit()
