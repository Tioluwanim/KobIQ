import asyncio
import re
from datetime import timedelta
from uuid import uuid4

import jwt
import pytest
from sqlalchemy import NullPool
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.exceptions import AuthenticationError
from app.core.security import create_access_token, decode_access_token
from app.modules.auth import service
from tests.conftest import TEST_DATABASE_URL, TEST_JWT_SECRET, make_settings
from tests.integration.conftest import Api, bearer, sql

pytestmark = pytest.mark.integration

ME = "/api/v1/users/me"


def test_register_verify_login_and_read_profile(api: Api) -> None:
    tokens = api.signed_up("Ada@Example.com".lower())
    me = api.client.get(ME, headers=bearer(tokens))
    assert me.status_code == 200
    body = me.json()
    assert body["email"] == "ada@example.com"
    assert body["phone_number"] == "+2348031234567"
    assert body["role"] == "student"
    assert body["email_verified"] is True
    assert "password" not in me.text


def test_passwords_and_tokens_are_never_stored_in_plain_text(api: Api) -> None:
    api.register()
    link_token = api.outbox.token("ada@example.com")
    verify = {"token": link_token, "password": api.PASSWORD}
    pending = str(sql("SELECT token_hash FROM one_time_tokens"))
    assert link_token not in pending
    assert api.client.post("/api/v1/auth/verify-email", json=verify).status_code == 204
    tokens = api.login().json()
    ((password_hash,),) = sql("SELECT password_hash FROM users")
    assert password_hash.startswith("$argon2id$")
    stored = str(sql("SELECT token_hash FROM one_time_tokens")) + str(
        sql("SELECT token_hash FROM refresh_tokens")
    )
    assert link_token not in stored
    assert tokens["refresh_token"] not in stored


def test_registration_does_not_reveal_existing_accounts(api: Api) -> None:
    api.signed_up()
    first = api.register("new@example.com")
    again = api.register("ADA@example.com", password="another-long-password")
    assert (first.status_code, first.json()) == (again.status_code, again.json())
    assert len(sql("SELECT id FROM users")) == 2
    assert api.outbox.sent[-1].subject == "You already have a KobIQ account"
    assert api.login(password="another-long-password").status_code == 401


@pytest.mark.parametrize(
    "overrides",
    [
        {"email": "not-an-email"},
        {"password": "short"},
        {"password": "x" * 129},
        {"first_name": "   "},
        {"first_name": "Ada\x00"},
        {"phone_number": "12345"},
        {"role": "admin"},
        {"status": "active"},
    ],
)
def test_invalid_or_privileged_registration_is_rejected(
    api: Api, overrides: dict[str, str]
) -> None:
    response = api.register(**overrides)
    assert response.status_code == 422, response.text
    assert sql("SELECT id FROM users") == []


def test_sql_in_input_is_stored_as_text(api: Api) -> None:
    name = "Robert'); DROP TABLE users;--"
    api.register(first_name=name)
    assert sql("SELECT first_name FROM users") == [(name,)]


def test_bad_logins_look_identical(api: Api) -> None:
    api.register()
    wrong = api.login(password="wrong-password-123")
    unknown = api.login("nobody@example.com")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["error"]["message"] == unknown.json()["error"]["message"]


def test_refresh_rotates_and_reuse_kills_the_session(api: Api) -> None:
    first = api.signed_up()
    url = "/api/v1/auth/refresh"
    second = api.client.post(url, json={"refresh_token": first["refresh_token"]}).json()
    assert second["refresh_token"] != first["refresh_token"]
    assert api.client.get(ME, headers=bearer(second)).status_code == 200

    replay = api.client.post(url, json={"refresh_token": first["refresh_token"]})
    assert replay.status_code == 401
    # the thief and the owner are both signed out
    assert api.client.get(ME, headers=bearer(second)).status_code == 401
    after = api.client.post(url, json={"refresh_token": second["refresh_token"]})
    assert after.status_code == 401
    assert ("session.refresh_reuse_detected",) in sql("SELECT action FROM audit_logs")


def test_simultaneous_refreshes_cannot_both_succeed(api: Api) -> None:
    raw = api.signed_up()["refresh_token"]

    async def race() -> list[object]:
        engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
        sessions = async_sessionmaker(engine, expire_on_commit=False)

        async def attempt() -> object:
            async with sessions() as session:
                return await service.refresh(session, make_settings(), raw)

        results = await asyncio.gather(attempt(), attempt(), return_exceptions=True)
        await engine.dispose()
        return list(results)

    results = asyncio.run(race())
    failures = [r for r in results if isinstance(r, AuthenticationError)]
    assert len(failures) == 1, results


def test_logout_revokes_only_that_session(api: Api) -> None:
    phone = api.signed_up()
    laptop = api.login().json()
    body = {"refresh_token": phone["refresh_token"]}
    assert api.client.post("/api/v1/auth/logout", json=body).status_code == 204
    assert api.client.post("/api/v1/auth/logout", json=body).status_code == 204  # idempotent
    assert api.client.get(ME, headers=bearer(phone)).status_code == 401
    assert api.client.post("/api/v1/auth/refresh", json=body).status_code == 401
    assert api.client.get(ME, headers=bearer(laptop)).status_code == 200

    assert api.client.post("/api/v1/auth/logout-all", headers=bearer(laptop)).status_code == 204
    assert api.client.get(ME, headers=bearer(laptop)).status_code == 401


def test_expired_session_cannot_refresh_or_be_used(api: Api) -> None:
    tokens = api.signed_up()
    sql("UPDATE auth_sessions SET expires_at = now() - interval '1 second'")
    body = {"refresh_token": tokens["refresh_token"]}
    assert api.client.post("/api/v1/auth/refresh", json=body).status_code == 401
    assert api.client.get(ME, headers=bearer(tokens)).status_code == 401


def test_forged_and_expired_access_tokens_are_rejected(api: Api) -> None:
    tokens = api.signed_up()
    claims = decode_access_token(tokens["access_token"], TEST_JWT_SECRET)
    assert claims is not None
    payload = jwt.decode(tokens["access_token"], options={"verify_signature": False})
    bad = [
        create_access_token(claims.user_id, claims.session_id, TEST_JWT_SECRET, timedelta(-1)),
        create_access_token(claims.user_id, claims.session_id, "x" * 40, timedelta(minutes=5)),
        create_access_token(uuid4(), claims.session_id, TEST_JWT_SECRET, timedelta(minutes=5)),
        jwt.encode(payload, "", algorithm="none"),
        tokens["refresh_token"],
        "garbage",
    ]
    for token in bad:
        response = api.client.get(ME, headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401, token
        assert response.headers["WWW-Authenticate"] == "Bearer"
    assert api.client.get(ME).status_code == 401


def test_verification_links_work_once_and_the_newest_wins(api: Api) -> None:
    api.register()
    old = api.outbox.token("ada@example.com")
    body = {"email": "ada@example.com"}
    assert api.client.post("/api/v1/auth/verify-email/resend", json=body).status_code == 202
    new = api.outbox.token("ada@example.com")

    def verify(token: str, password: str = api.PASSWORD) -> int:
        payload = {"token": token, "password": password}
        status: int = api.client.post("/api/v1/auth/verify-email", json=payload).status_code
        return status

    assert verify(old) == 400
    assert verify(new, "wrong-password-123") == 400  # does not spend the link
    assert verify(new) == 204
    assert verify(new) == 400


def test_password_reset(api: Api) -> None:
    before = api.signed_up()
    url = "/api/v1/auth/password/forgot"
    known = api.client.post(url, json={"email": "ada@example.com"})
    sent = len(api.outbox.sent)
    unknown = api.client.post(url, json={"email": "nobody@example.com"})
    assert known.json() == unknown.json()
    assert len(api.outbox.sent) == sent  # nothing is mailed to strangers

    token = api.outbox.token("ada@example.com")
    # a reset token is not a verification token
    body = {"token": token, "password": api.PASSWORD}
    wrong = api.client.post("/api/v1/auth/verify-email", json=body)
    assert wrong.status_code == 400
    reset = {"token": token, "new_password": "a-brand-new-password"}
    assert api.client.post("/api/v1/auth/password/reset", json=reset).status_code == 204
    assert api.client.post("/api/v1/auth/password/reset", json=reset).status_code == 400
    assert api.client.get(ME, headers=bearer(before)).status_code == 401
    assert api.login().status_code == 401
    assert api.login(password="a-brand-new-password").status_code == 200


def test_expired_reset_link_is_refused(api: Api) -> None:
    api.signed_up()
    api.client.post("/api/v1/auth/password/forgot", json={"email": "ada@example.com"})
    sql("UPDATE one_time_tokens SET expires_at = now() - interval '1 second'")
    reset = {"token": api.outbox.token("ada@example.com"), "new_password": "a-new-password-1"}
    assert api.client.post("/api/v1/auth/password/reset", json=reset).status_code == 400


def test_password_change_keeps_this_device_and_drops_others(api: Api) -> None:
    here = api.signed_up()
    there = api.login().json()
    api.client.post("/api/v1/auth/password/forgot", json={"email": "ada@example.com"})
    reset_token = api.outbox.token("ada@example.com")
    url = "/api/v1/auth/password/change"
    body = {"current_password": "wrong-password-123", "new_password": "a-brand-new-password"}
    assert api.client.post(url, json=body, headers=bearer(here)).status_code == 403
    body["current_password"] = api.PASSWORD
    assert api.client.post(url, json=body, headers=bearer(here)).status_code == 204
    assert api.client.get(ME, headers=bearer(here)).status_code == 200
    assert api.client.get(ME, headers=bearer(there)).status_code == 401
    reset = {"token": reset_token, "new_password": "yet-another-password"}
    assert api.client.post("/api/v1/auth/password/reset", json=reset).status_code == 400


def test_login_is_rate_limited_per_account(api: Api) -> None:
    api.signed_up()
    for _ in range(9):  # signing up used one of the ten
        assert api.login(password="wrong-password-123").status_code == 401
    blocked = api.login()  # even the right password waits
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0
    assert api.login("other@example.com").status_code == 401  # others are unaffected


def test_email_sending_is_rate_limited(api: Api) -> None:
    body = {"email": "ada@example.com"}
    codes = [
        api.client.post("/api/v1/auth/password/forgot", json=body).status_code for _ in range(4)
    ]
    assert codes == [202, 202, 202, 429]


def test_auth_fails_closed_without_redis(api: Api) -> None:
    from redis.asyncio import Redis

    api.client.app.state.redis = Redis.from_url("redis://127.0.0.1:1/0")  # type: ignore[attr-defined]
    response = api.login()
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "service_unavailable"


def test_links_are_not_logged(api: Api, capsys: pytest.CaptureFixture[str]) -> None:
    api.register()
    token = api.outbox.token("ada@example.com")
    verify = {"token": token, "password": api.PASSWORD}
    api.client.post("/api/v1/auth/verify-email", json=verify)
    captured = capsys.readouterr()
    for secret in (token, api.PASSWORD):
        assert not re.search(re.escape(secret), captured.out + captured.err)
