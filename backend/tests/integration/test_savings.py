import asyncio
from datetime import timedelta
from typing import Any
from uuid import UUID, uuid4

import pytest
from sqlalchemy import NullPool, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.modules.financial_profiles.service import lagos_today
from app.modules.savings import service
from app.modules.savings.schemas import ContributionCreate
from app.modules.users.models import User
from tests.conftest import TEST_DATABASE_URL
from tests.integration.conftest import Api, bearer, sql

pytestmark = pytest.mark.integration

S = "/api/v1/savings"


def plan_body(**overrides: Any) -> dict[str, Any]:
    return {
        "name": "Laptop RAM",
        "target_amount": "40000",
        "target_date": (lagos_today() + timedelta(days=70)).isoformat(),
        "planned_amount": "4000",
        "cadence": "weekly",
        **overrides,
    }


def key() -> dict[str, str]:
    return {"Idempotency-Key": uuid4().hex}


class Saver:
    def __init__(self, api: Api, email: str = "ada@example.com", **plan: Any) -> None:
        self.api = api
        self.auth = bearer(api.signed_up(email))
        created = api.client.post(f"{S}/plans", json=plan_body(**plan), headers=self.auth)
        assert created.status_code == 201, created.text
        self.url = f"{S}/plans/{created.json()['id']}"

    def add(self, amount: str, headers: dict[str, str] | None = None, **extra: Any) -> Any:
        return self.api.client.post(
            f"{self.url}/contributions",
            json={"amount": amount, **extra},
            headers={**self.auth, **(headers or key())},
        )

    def progress(self) -> dict[str, Any]:
        result: dict[str, Any] = self.api.client.get(self.url, headers=self.auth).json()["progress"]
        return result

    def do(self, action: str) -> Any:
        return self.api.client.post(f"{self.url}/{action}", headers=self.auth)


def test_a_new_plan_has_a_plan_but_no_money(api: Api) -> None:
    saver = Saver(api)
    progress = saver.progress()
    assert progress["total_recorded"] == "0.00"
    assert progress["held_by_partner"] is None
    assert progress["needed_per_week"] == "4000.00"
    assert progress["behind_by"] == "0.00"
    # ten weekly contributions, the first one today
    assert progress["projected_completion"] == (lagos_today() + timedelta(days=63)).isoformat()


def test_saving_on_schedule_does_not_move_the_finish_date(api: Api) -> None:
    saver = Saver(api)
    planned = saver.progress()["projected_completion"]
    saver.add("4000")
    assert saver.progress()["projected_completion"] == planned


def test_reported_and_confirmed_stay_separate(api: Api) -> None:
    saver = Saver(api)
    reported = saver.add("10000")
    assert reported.json()["evidence"] == "USER_REPORTED"
    forged = saver.add("5", evidence="PAYMENT_CONFIRMED")
    assert forged.status_code == 422

    sql(
        "INSERT INTO savings_contributions (id, plan_id, user_id, amount, contributed_on, "
        "evidence, payment_reference) SELECT gen_random_uuid(), id, user_id, 2000, current_date, "
        "'PAYMENT_CONFIRMED', 'KBQ-test-reference' FROM savings_plans"
    )
    progress = saver.progress()
    assert (progress["reported"], progress["payment_confirmed"]) == ("10000.00", "2000.00")
    assert progress["total_recorded"] == "12000.00"
    assert (progress["percent_recorded"], progress["percent_confirmed"]) == ("30.00", "5.00")

    ((confirmed_id,),) = sql(
        "SELECT id FROM savings_contributions WHERE evidence = 'PAYMENT_CONFIRMED'"
    )
    assert saver.do(f"contributions/{confirmed_id}/void").status_code == 409


@pytest.mark.parametrize(
    ("evidence", "reference"), [("PAYMENT_CONFIRMED", "NULL"), ("USER_REPORTED", "'ref'")]
)
def test_database_refuses_confirmation_without_a_payment(
    api: Api, evidence: str, reference: str
) -> None:
    Saver(api)
    statement = (
        "INSERT INTO savings_contributions (id, plan_id, user_id, amount, contributed_on, "  # noqa: S608
        "evidence, payment_reference) SELECT gen_random_uuid(), id, user_id, 1, current_date, "
        f"'{evidence}', {reference} FROM savings_plans"
    )
    with pytest.raises(IntegrityError, match="confirmed_has_reference"):
        sql(statement)


def test_retries_do_not_double_count(api: Api) -> None:
    saver = Saver(api)
    once = key()
    first = saver.add("500", once)
    retry = saver.add("500", once)
    assert first.json() == retry.json()
    assert saver.add("900", once).status_code == 409  # same key, different request
    assert saver.add("500", {}).status_code == 201  # helper supplies a fresh key
    assert saver.progress()["total_recorded"] == "1000.00"

    bare = api.client.post(f"{saver.url}/contributions", json={"amount": "1"}, headers=saver.auth)
    assert bare.status_code == 422  # the key is required

    other_plan = api.client.post(f"{S}/plans", json=plan_body(), headers=saver.auth).json()["id"]
    reused = api.client.post(
        f"{S}/plans/{other_plan}/contributions",
        json={"amount": "500"},
        headers={**saver.auth, **once},
    )
    assert reused.status_code == 409

    saver.do("cancel")
    assert saver.add("500", once).json() == first.json()  # a late retry still succeeds


def test_simultaneous_retries_create_one_contribution(api: Api) -> None:
    saver = Saver(api)
    plan_id = UUID(saver.url.rsplit("/", 1)[1])

    async def race() -> list[object]:
        engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
        sessions = async_sessionmaker(engine, expire_on_commit=False)

        async def attempt() -> object:
            async with sessions() as session:
                user_id = await session.scalar(select(User.id))
                assert user_id
                data = ContributionCreate(amount="750")
                row = await service.report_contribution(
                    session,
                    user_id,
                    plan_id,
                    data,
                    "same-key-0123456789",
                )
                return row.id

        results = await asyncio.gather(*(attempt() for _ in range(5)))
        await engine.dispose()
        return list(results)

    assert len(set(asyncio.run(race()))) == 1
    assert saver.progress()["total_recorded"] == "750.00"


def test_voiding_keeps_history(api: Api) -> None:
    saver = Saver(api)
    row = saver.add("3000").json()["id"]
    assert saver.do(f"contributions/{row}/void").json()["voided"] is True
    assert saver.do(f"contributions/{row}/void").status_code == 200  # repeatable
    assert saver.progress()["total_recorded"] == "0.00"
    history = api.client.get(f"{S}/contributions", headers=saver.auth).json()
    assert history["total"] == 1


def test_status_rules(api: Api) -> None:
    saver = Saver(api, target_amount="1000", planned_amount="100")
    assert saver.do("complete").status_code == 409  # nothing saved yet
    assert saver.do("pause").json()["status"] == "PAUSED"
    assert saver.do("pause").status_code == 200
    assert saver.progress()["behind_by"] is None
    assert saver.do("resume").json()["status"] == "ACTIVE"
    row = saver.add("1000").json()["id"]
    assert saver.do("complete").json()["status"] == "COMPLETED"
    for action in ("pause", "resume", "cancel"):
        assert saver.do(action).status_code == 409
    assert saver.add("1").status_code == 409
    assert saver.do(f"contributions/{row}/void").status_code == 409
    patch = api.client.patch(saver.url, json={"name": "x"}, headers=saver.auth)
    assert patch.status_code == 409


def test_time_spent_paused_is_not_counted_as_missed(api: Api) -> None:
    saver = Saver(api)
    sql("UPDATE savings_plans SET schedule_from = schedule_from - 21")
    assert saver.progress()["behind_by"] == "12000.00"
    saver.do("pause")
    saver.do("resume")
    assert saver.progress()["behind_by"] == "0.00"


@pytest.mark.parametrize(
    "overrides",
    [
        {"target_amount": 100.5},
        {"target_amount": "0"},
        {"cadence": None},
        {"cadence": "yearly"},
        {"status": "COMPLETED"},
        {"target_date": "2001-01-01"},
        {"start_date": "2001-01-01"},
    ],
)
def test_invalid_plans(api: Api, overrides: dict[str, Any]) -> None:
    auth = bearer(api.signed_up())
    response = api.client.post(f"{S}/plans", json=plan_body(**overrides), headers=auth)
    assert response.status_code in (400, 422), response.text
    assert sql("SELECT id FROM savings_plans") == []


def test_updates(api: Api) -> None:
    saver = Saver(api)

    def patch(body: dict[str, Any]) -> Any:
        return api.client.patch(saver.url, json=body, headers=saver.auth)

    assert patch({"cadence": None}).status_code == 400
    assert patch({"name": None}).status_code == 400
    goal_only = patch({"cadence": None, "planned_amount": None}).json()
    assert goal_only["cadence"] is None
    assert goal_only["progress"]["expected_by_now"] is None


def test_another_students_savings_are_unreachable(api: Api) -> None:
    ada = Saver(api)
    row = ada.add("100").json()["id"]
    eve = Saver(api, "eve@example.com")
    client, auth = api.client, eve.auth
    assert client.get(ada.url, headers=auth).status_code == 404
    assert client.patch(ada.url, json={"name": "x"}, headers=auth).status_code == 404
    assert client.post(f"{ada.url}/cancel", headers=auth).status_code == 404
    assert client.get(f"{ada.url}/contributions", headers=auth).status_code == 404
    added = client.post(f"{ada.url}/contributions", json={"amount": "1"}, headers={**auth, **key()})
    assert added.status_code == 404
    for url in (f"{ada.url}/contributions/{row}/void", f"{eve.url}/contributions/{row}/void"):
        assert client.post(url, headers=auth).status_code == 404
    assert client.get(f"{S}/contributions", headers=auth).json()["total"] == 0
    assert ada.progress()["total_recorded"] == "100.00"


def test_overview_compares_the_plan_with_what_is_left(api: Api) -> None:
    saver = Saver(api)
    before = api.client.get(f"{S}/overview", headers=saver.auth).json()
    assert (before["available_to_save"], before["plan_fits"]) == (None, None)
    none = {"declared_none": ["income", "expense", "commitment"]}
    api.client.put("/api/v1/finance/preferences", json=none, headers=saver.auth)
    after = api.client.get(f"{S}/overview", headers=saver.auth).json()
    assert after["available_to_save"] == "0.00"
    assert after["plan_fits"] is False


def test_saving_on_the_day_a_plan_resumes_counts_for_that_day(api: Api) -> None:
    saver = Saver(api)
    saver.add("4000")
    saver.do("pause")
    saver.do("resume")
    # look at it from tomorrow
    sql("UPDATE savings_plans SET schedule_from = schedule_from - 1")
    sql("UPDATE savings_contributions SET contributed_on = contributed_on - 1")
    assert saver.progress()["behind_by"] == "0.00"


def test_overview_ignores_goals_already_reached(api: Api) -> None:
    saver = Saver(api, target_amount="1000")

    def planned() -> str:
        response = api.client.get(f"{S}/overview", headers=saver.auth)
        result: str = response.json()["planned_this_month"]
        return result

    assert planned() != "0.00"
    saver.add("1000")
    assert planned() == "0.00"
