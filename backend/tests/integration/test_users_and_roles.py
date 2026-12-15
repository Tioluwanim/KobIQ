import asyncio

import pytest
from sqlalchemy.exc import DBAPIError

from scripts.create_admin import promote
from tests.integration.conftest import Api, bearer, sql

pytestmark = pytest.mark.integration

ADMIN = "/api/v1/admin"


def _id(email: str) -> str:
    ((user_id,),) = sql(f"SELECT id FROM users WHERE email = '{email}'")  # noqa: S608
    return str(user_id)


_ROUTINE = {"login.succeeded", "email.verified"}


def _actions() -> list[str]:
    rows = sql("SELECT action FROM audit_logs ORDER BY created_at")
    return [a for (a,) in rows if a not in _ROUTINE]


def test_profile_update_changes_only_allowed_fields(api: Api) -> None:
    tokens = api.signed_up()
    url = "/api/v1/users/me"
    ok = api.client.patch(url, json={"first_name": "  Adaeze "}, headers=bearer(tokens))
    assert ok.json()["first_name"] == "Adaeze"
    assert ok.json()["last_name"] == "Obi"
    for body in ({"role": "admin"}, {"email": "x@example.com"}, {"email_verified": True}):
        assert api.client.patch(url, json=body, headers=bearer(tokens)).status_code == 422


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("get", "/users", None),
        ("get", "/users/{id}", None),
        ("put", "/users/{id}/role", {"role": "admin"}),
        ("post", "/users/{id}/suspend", {"reason": "x"}),
        ("post", "/users/{id}/reactivate", {"reason": "x"}),
        ("get", "/audit-logs", None),
    ],
)
def test_students_and_anonymous_callers_get_no_admin_access(
    api: Api, method: str, path: str, body: dict[str, str] | None
) -> None:
    student = api.signed_up()
    api.signed_up("victim@example.com")
    url = ADMIN + path.format(id=_id("victim@example.com"))
    kwargs = {"json": body} if body else {}
    assert api.client.request(method, url, headers=bearer(student), **kwargs).status_code == 403
    assert api.client.request(method, url, **kwargs).status_code == 401
    assert sql("SELECT role, status FROM users WHERE email = 'victim@example.com'") == [
        ("student", "active")
    ]


def test_support_sees_masked_contacts_and_cannot_manage(api: Api) -> None:
    api.signed_up()
    support = api.staff("help@example.com", "support")
    url = f"{ADMIN}/users/{_id('ada@example.com')}"
    seen = api.client.get(url, headers=bearer(support)).json()
    assert seen["email"] == "a***@example.com"
    assert seen["phone_number"] == "*******4567"
    listing = api.client.get(f"{ADMIN}/users", headers=bearer(support))
    assert listing.status_code == 200
    assert "ada@example.com" not in listing.text
    denied = api.client.put(f"{url}/role", json={"role": "admin"}, headers=bearer(support))
    assert denied.status_code == 403
    assert api.client.get(f"{ADMIN}/audit-logs", headers=bearer(support)).status_code == 403
    assert _actions() == ["user.viewed", "users.listed"]


def test_admin_actions_take_effect_at_once_and_are_audited(api: Api) -> None:
    student = api.signed_up()
    admin = api.staff("boss@example.com", "admin")
    url = f"{ADMIN}/users/{_id('ada@example.com')}"
    headers = bearer(admin)

    promoted = api.client.put(f"{url}/role", json={"role": "support"}, headers=headers)
    assert promoted.json()["role"] == "support"
    assert api.client.get("/api/v1/users/me", headers=bearer(student)).status_code == 401

    relogged = api.login().json()
    suspended = api.client.post(f"{url}/suspend", json={"reason": "abuse"}, headers=headers)
    assert suspended.json()["status"] == "suspended"
    assert api.client.get("/api/v1/users/me", headers=bearer(relogged)).status_code == 401
    assert api.login().status_code == 403
    assert api.login(password="wrong-password-123").status_code == 401  # status not revealed

    api.client.post(f"{url}/reactivate", json={"reason": "appeal"}, headers=headers)
    assert api.login().status_code == 200

    log = api.client.get(f"{ADMIN}/audit-logs?limit=100", headers=headers).json()
    log["items"] = [e for e in log["items"] if e["action"] not in _ROUTINE]
    assert [e["action"] for e in log["items"]] == [
        "user.reactivated",
        "user.suspended",
        "user.role_changed",
    ]
    assert log["items"][-1]["details"] == {"from": "student", "to": "support"}
    assert log["items"][-1]["request_id"]


def test_admins_cannot_lock_themselves_out_or_promote_unverified_users(api: Api) -> None:
    api.signed_up("new@example.com", verify=False)
    admin = api.staff("boss@example.com", "admin")
    me = f"{ADMIN}/users/{_id('boss@example.com')}"
    own = api.client.put(f"{me}/role", json={"role": "student"}, headers=bearer(admin))
    assert own.status_code == 409
    other = f"{ADMIN}/users/{_id('new@example.com')}/role"
    unverified = api.client.put(other, json={"role": "admin"}, headers=bearer(admin))
    assert unverified.status_code == 409


def test_unknown_user_and_oversized_page(api: Api) -> None:
    admin = api.staff("boss@example.com", "admin")
    missing = f"{ADMIN}/users/00000000-0000-0000-0000-000000000000"
    assert api.client.get(missing, headers=bearer(admin)).status_code == 404
    assert api.client.get(f"{ADMIN}/users/abc", headers=bearer(admin)).status_code == 422
    assert api.client.get(f"{ADMIN}/users?limit=1000", headers=bearer(admin)).status_code == 422


@pytest.mark.parametrize(
    "statement",
    ["UPDATE audit_logs SET action = 'x'", "DELETE FROM audit_logs", "TRUNCATE audit_logs"],
)
def test_audit_log_is_append_only(api: Api, statement: str) -> None:
    api.signed_up()
    admin = api.staff("boss@example.com", "admin")
    api.client.get(f"{ADMIN}/users", headers=bearer(admin))
    with pytest.raises(DBAPIError, match="append-only"):
        sql(statement)


def test_first_admin_script(api: Api, monkeypatch: pytest.MonkeyPatch) -> None:
    from tests.conftest import make_settings

    monkeypatch.setattr("scripts.create_admin.get_settings", make_settings)
    api.signed_up("new@example.com", verify=False)
    with pytest.raises(SystemExit):
        asyncio.run(promote("new@example.com"))
    api.signed_up()
    asyncio.run(promote("ADA@example.com"))
    assert sql("SELECT role FROM users WHERE email = 'ada@example.com'") == [("admin",)]
    assert _actions() == ["user.role_changed"]
