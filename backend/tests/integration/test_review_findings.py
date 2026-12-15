"""Regression tests for the defects found in the Phase 2 security review."""

import asyncio
from collections.abc import Awaitable, Callable
from uuid import UUID

import pytest
from sqlalchemy import NullPool, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.exceptions import AppError, AuthenticationError
from app.modules.auth import service
from app.modules.auth.dependencies import Principal
from app.modules.auth.models import AuthSession
from app.modules.users import service as users_service
from app.modules.users.models import User
from app.modules.users.permissions import Role
from tests.conftest import TEST_DATABASE_URL
from tests.integration.conftest import Api, bearer, sql

pytestmark = pytest.mark.integration

VICTIM = "ada@example.com"
ATTACKER_PASSWORD = "attacker-password-1"
AUTH = "/api/v1/auth"


def _verify(api: Api, password: str) -> int:
    body = {"token": api.outbox.token(VICTIM), "password": password}
    status: int = api.client.post(f"{AUTH}/verify-email", json=body).status_code
    return status


def test_victim_clicking_an_attackers_link_does_not_verify_it(api: Api) -> None:
    api.register(password=ATTACKER_PASSWORD)
    assert api.login(password=ATTACKER_PASSWORD).status_code == 401  # nothing before proof
    assert _verify(api, api.PASSWORD) == 400
    assert api.login(password=ATTACKER_PASSWORD).status_code == 401


def test_owner_signing_up_replaces_an_unverified_squatter(api: Api) -> None:
    api.register(password=ATTACKER_PASSWORD, first_name="Mallory", phone_number="+2348099999999")
    attackers_link = api.outbox.token(VICTIM)
    api.register()
    body = {"token": attackers_link, "password": ATTACKER_PASSWORD}
    assert api.client.post(f"{AUTH}/verify-email", json=body).status_code == 400
    assert _verify(api, api.PASSWORD) == 204
    assert api.login(password=ATTACKER_PASSWORD).status_code == 401
    me = api.client.get("/api/v1/users/me", headers=bearer(api.login().json())).json()
    assert (me["first_name"], me["phone_number"]) == ("Ada", "+2348031234567")


def test_unverified_accounts_cannot_be_reset_into(api: Api) -> None:
    api.register(password=ATTACKER_PASSWORD)
    sent = len(api.outbox.sent)
    api.client.post(f"{AUTH}/password/forgot", json={"email": VICTIM})
    assert api.outbox.sent[sent].subject == "Finish signing up for KobIQ"
    assert "#token=" not in api.outbox.sent[sent].body


def test_sign_up_does_not_reveal_accounts_through_login(api: Api) -> None:
    api.signed_up()
    for email in (VICTIM, "fresh@example.com"):
        api.register(email, password=ATTACKER_PASSWORD)
    existing = api.login(VICTIM, ATTACKER_PASSWORD)
    fresh = api.login("fresh@example.com", ATTACKER_PASSWORD)
    assert existing.status_code == fresh.status_code == 401
    assert existing.json()["error"]["message"] == fresh.json()["error"]["message"]


Sessions = async_sessionmaker[AsyncSession]


def _race(scenario: Callable[[Sessions], Awaitable[None]]) -> None:
    async def run() -> None:
        engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
        try:
            await scenario(async_sessionmaker(engine, expire_on_commit=False))
        finally:
            await engine.dispose()

    asyncio.run(run())


async def _load(session: AsyncSession, email: str) -> tuple[User, UUID]:
    """What a request holds after authentication: the user and session as first read."""
    user = (await session.scalars(select(User).where(User.email == email))).one()
    session_id = (
        await session.scalars(
            select(AuthSession.id).where(
                AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None)
            )
        )
    ).first()
    assert session_id
    return user, session_id


def test_a_password_change_already_in_flight_cannot_undo_a_reset(api: Api) -> None:
    api.signed_up()
    api.client.post(f"{AUTH}/password/forgot", json={"email": VICTIM})
    token = api.outbox.token(VICTIM)

    async def scenario(sessions: Sessions) -> None:
        async with sessions() as stale:
            user, session_id = await _load(stale, VICTIM)
            async with sessions() as other:
                await service.reset_password(other, token, "owners-new-password")
            with pytest.raises(AuthenticationError):
                await service.change_password(
                    stale, user, session_id, api.PASSWORD, ATTACKER_PASSWORD
                )

    _race(scenario)
    assert api.login(password="owners-new-password").status_code == 200
    assert api.login(password=ATTACKER_PASSWORD).status_code == 401


def test_a_suspended_admin_cannot_finish_an_action(api: Api) -> None:
    api.signed_up("accomplice@example.com")
    api.staff("rogue@example.com", "admin")
    ((accomplice,),) = sql("SELECT id FROM users WHERE email = 'accomplice@example.com'")

    async def scenario(sessions: Sessions) -> None:
        async with sessions() as stale:
            user, session_id = await _load(stale, "rogue@example.com")
            async with sessions() as other, other.begin():
                await other.execute(
                    text("UPDATE users SET status = 'suspended' WHERE email = 'rogue@example.com'")
                )
            with pytest.raises(AppError):
                await users_service.change_role(
                    stale, Principal(user, session_id), accomplice, Role.ADMIN
                )

    _race(scenario)
    query = f"SELECT role FROM users WHERE id = '{accomplice}'"  # noqa: S608 - test value
    assert sql(query) == [("student",)]


def test_two_admins_demoting_each_other_do_not_deadlock(api: Api) -> None:
    api.staff("a@example.com", "admin")
    api.staff("b@example.com", "admin")

    async def scenario(sessions: Sessions) -> None:
        async with sessions() as first, sessions() as second:
            a, a_session = await _load(first, "a@example.com")
            b, b_session = await _load(second, "b@example.com")
            results = await asyncio.gather(
                users_service.change_role(first, Principal(a, a_session), b.id, Role.STUDENT),
                users_service.change_role(second, Principal(b, b_session), a.id, Role.STUDENT),
                return_exceptions=True,
            )
        failures = [r for r in results if isinstance(r, BaseException)]
        assert len(failures) == 1, results
        assert isinstance(failures[0], AppError), failures  # refused cleanly, not a 500

    _race(scenario)


def test_concurrent_reset_requests_leave_one_live_link(api: Api) -> None:
    api.signed_up()

    async def scenario(sessions: Sessions) -> None:
        from tests.conftest import make_settings

        async def ask() -> None:
            async with sessions() as session:
                await service.request_email(session, make_settings(), VICTIM, "reset_password")

        await asyncio.gather(*(ask() for _ in range(5)))

    _race(scenario)
    live = sql(
        "SELECT id FROM one_time_tokens WHERE purpose = 'reset_password' AND used_at IS NULL"
    )
    assert len(live) == 1


def test_others_cannot_use_up_the_owners_recovery_quota(api: Api) -> None:
    api.signed_up()
    for _ in range(4):
        api.client.post(f"{AUTH}/verify-email/resend", json={"email": VICTIM})
    response = api.client.post(f"{AUTH}/password/forgot", json={"email": VICTIM})
    assert response.status_code == 202


def test_guessing_from_many_addresses_hits_an_account_ceiling(
    api: Api, monkeypatch: pytest.MonkeyPatch
) -> None:
    address = iter(range(10_000))
    monkeypatch.setattr("app.modules.auth.routes._ip", lambda _: f"10.0.0.{next(address) // 5}")
    codes = [api.login(password="wrong-password-123").status_code for _ in range(101)]
    assert codes[:100] == [401] * 100
    assert codes[100] == 429


def test_signing_out_everywhere_cannot_deadlock_a_password_change(api: Api) -> None:
    """A password change holds the user row, then revokes sessions. Match that order."""
    api.signed_up()

    async def scenario(sessions: Sessions) -> None:
        async with sessions() as changing, sessions() as leaving:
            user, _ = await _load(changing, VICTIM)
            await changing.refresh(user, with_for_update=True)
            logout = asyncio.create_task(service.logout_all(leaving, user.id))
            await asyncio.sleep(0.5)  # let it run until it has to wait
            await service.revoke_sessions(changing, user.id, "password_changed")
            await changing.commit()
            await logout

    _race(scenario)
