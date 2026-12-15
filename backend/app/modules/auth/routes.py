import logging

from fastapi import APIRouter, BackgroundTasks, Request
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.dependencies import RedisDep, SessionDep, SettingsDep
from app.core.config import Settings
from app.core.security import token_digest
from app.modules.auth import rate_limit, service
from app.modules.auth.dependencies import PrincipalDep
from app.modules.auth.models import RESET_PASSWORD, VERIFY_EMAIL
from app.modules.auth.schemas import (
    ChangePasswordRequest,
    EmailRequest,
    FirebaseRequest,
    LoginRequest,
    Message,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenPair,
    VerifyEmailRequest,
)
from app.modules.notifications.email import Email, EmailSender, deliver

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)

_SENT = Message(message="If the address can receive it, an email is on its way.")


def _ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _send(request: Request, tasks: BackgroundTasks, email: Email | None) -> None:
    # After the response, so timing does not reveal whether an account exists.
    if email:
        tasks.add_task(deliver, request.app.state.email_sender, email)


async def _limit_address(redis: Redis, purpose: str, email: str, ip: str) -> None:
    """Each purpose has its own counters, so using up one does not block the others."""
    await rate_limit.enforce(redis, rate_limit.EMAIL_PER_ACCOUNT, f"{purpose}|{email}|{ip}")
    await rate_limit.enforce(redis, rate_limit.EMAIL_PER_ADDRESS, f"{purpose}|{email}")


@router.post("/register", status_code=202)
async def register(
    data: RegisterRequest,
    request: Request,
    tasks: BackgroundTasks,
    session: SessionDep,
    settings: SettingsDep,
    redis: RedisDep,
) -> Message:
    await rate_limit.enforce(redis, rate_limit.REGISTER_PER_IP, _ip(request))
    await _limit_address(redis, "register", data.email, _ip(request))
    _send(request, tasks, await service.register(session, settings, data))
    return _SENT


@router.post("/firebase")
async def firebase_login(
    data: FirebaseRequest,
    session: SessionDep,
    settings: SettingsDep,
) -> TokenPair:
    return await service.firebase_login(session, settings, data.id_token)


@router.post("/firebase/link", status_code=204)
async def firebase_link(
    data: FirebaseRequest,
    principal: PrincipalDep,
    session: SessionDep,
    settings: SettingsDep,
) -> None:
    await service.link_firebase(session, settings, principal.user, data.id_token)


@router.post("/login")
async def login(
    data: LoginRequest,
    request: Request,
    session: SessionDep,
    settings: SettingsDep,
    redis: RedisDep,
) -> TokenPair:
    await rate_limit.enforce(redis, rate_limit.LOGIN_PER_IP, _ip(request))
    # Keyed on account and address, so a stranger cannot lock the owner out.
    await rate_limit.enforce(redis, rate_limit.LOGIN_PER_ACCOUNT, f"{data.email}|{_ip(request)}")
    # A ceiling across all addresses, against guessing spread over many machines.
    await rate_limit.enforce(redis, rate_limit.LOGIN_PER_ACCOUNT_TOTAL, data.email)
    return await service.login(session, settings, data.email, data.password)


@router.post("/refresh")
async def refresh(
    data: RefreshRequest,
    request: Request,
    session: SessionDep,
    settings: SettingsDep,
    redis: RedisDep,
) -> TokenPair:
    await rate_limit.enforce(redis, rate_limit.REFRESH_PER_IP, _ip(request))
    return await service.refresh(session, settings, data.refresh_token)


@router.post("/logout", status_code=204)
async def logout(
    data: RefreshRequest, request: Request, session: SessionDep, redis: RedisDep
) -> None:
    await rate_limit.enforce(redis, rate_limit.REFRESH_PER_IP, _ip(request))
    await service.logout(session, data.refresh_token)


@router.post("/logout-all", status_code=204)
async def logout_all(principal: PrincipalDep, session: SessionDep) -> None:
    await service.logout_all(session, principal.user.id)


async def _issue_and_send(
    sessions: async_sessionmaker[AsyncSession],
    sender: EmailSender,
    settings: Settings,
    email: str,
    purpose: str,
) -> None:
    try:
        async with sessions() as session:
            message = await service.request_email(session, settings, email, purpose)
    except Exception as exc:
        logger.error("could not prepare email", extra={"error_type": type(exc).__name__})
        return
    if message:
        await deliver(sender, message)


async def _email_request(
    name: str,
    purpose: str,
    data: EmailRequest,
    request: Request,
    tasks: BackgroundTasks,
    settings: Settings,
    redis: Redis,
) -> Message:
    await rate_limit.enforce(redis, rate_limit.EMAIL_PER_IP, _ip(request))
    await _limit_address(redis, name, data.email, _ip(request))
    # The account lookup happens after the response, so timing cannot reveal the result.
    state = request.app.state
    tasks.add_task(
        _issue_and_send,
        state.session_factory,
        state.email_sender,
        settings,
        data.email,
        purpose,
    )
    return _SENT


@router.post("/verify-email/resend", status_code=202)
async def resend_verification(
    data: EmailRequest,
    request: Request,
    tasks: BackgroundTasks,
    settings: SettingsDep,
    redis: RedisDep,
) -> Message:
    return await _email_request("resend", VERIFY_EMAIL, data, request, tasks, settings, redis)


@router.post("/password/forgot", status_code=202)
async def forgot_password(
    data: EmailRequest,
    request: Request,
    tasks: BackgroundTasks,
    settings: SettingsDep,
    redis: RedisDep,
) -> Message:
    return await _email_request("forgot", RESET_PASSWORD, data, request, tasks, settings, redis)


@router.post("/verify-email", status_code=204)
async def verify_email(
    data: VerifyEmailRequest, request: Request, session: SessionDep, redis: RedisDep
) -> None:
    await rate_limit.enforce(redis, rate_limit.TOKEN_PER_IP, _ip(request))
    await rate_limit.enforce(redis, rate_limit.VERIFY_PER_LINK, token_digest(data.token))
    await service.verify_email(session, data.token, data.password)


@router.post("/password/reset", status_code=204)
async def reset_password(
    data: ResetPasswordRequest, request: Request, session: SessionDep, redis: RedisDep
) -> None:
    await rate_limit.enforce(redis, rate_limit.TOKEN_PER_IP, _ip(request))
    await service.reset_password(session, data.token, data.new_password)


@router.post("/password/change", status_code=204)
async def change_password(
    data: ChangePasswordRequest,
    principal: PrincipalDep,
    session: SessionDep,
    redis: RedisDep,
) -> None:
    await rate_limit.enforce(redis, rate_limit.PASSWORD_CHANGE, str(principal.session_id))
    await service.change_password(
        session, principal.user, principal.session_id, data.current_password, data.new_password
    )
