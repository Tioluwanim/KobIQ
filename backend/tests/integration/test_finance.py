from datetime import timedelta
from typing import Any

import pytest

from app.modules.financial_profiles.service import lagos_today
from tests.integration.conftest import Api, bearer, sql

pytestmark = pytest.mark.integration

F = "/api/v1/finance"


def record(**overrides: Any) -> dict[str, Any]:
    return {
        "kind": "expense",
        "name": "Feeding",
        "category": "Food",
        "amount": "1500.50",
        "frequency": "daily",
        "start_date": lagos_today().isoformat(),
        **overrides,
    }


def test_records_round_trip_with_provenance(api: Api) -> None:
    me = bearer(api.signed_up())
    created = api.client.post(f"{F}/records", json=record(), headers=me)
    assert created.status_code == 201, created.text
    body = created.json()
    assert (body["amount"], body["currency"], body["category"]) == ("1500.50", "NGN", "food")
    assert (body["source"], body["verification_status"]) == ("user", "USER_REPORTED")

    url = f"{F}/records/{body['id']}"
    changed = api.client.patch(url, json={"amount": 2000}, headers=me).json()
    assert changed["amount"] == "2000.00"
    listing = api.client.get(f"{F}/records?kind=expense", headers=me).json()
    assert listing["total"] == 1
    assert api.client.delete(url, headers=me).status_code == 204
    assert api.client.get(url, headers=me).status_code == 404


@pytest.mark.parametrize(
    "overrides",
    [
        {"amount": 1500.5},
        {"amount": "0"},
        {"amount": "-1"},
        {"amount": "1.001"},
        {"amount": "1000000000"},
        {"amount": "NaN"},
        {"amount": True},
        {"verification_status": "NOVAC_VERIFIED"},
        {"source": "novac"},
        {"user_id": "00000000-0000-0000-0000-000000000000"},
        {"start_date": "1800-01-01"},
        {"frequency": "one_off", "end_date": "2027-01-01"},
        {"category": "<script>"},
    ],
)
def test_bad_or_forged_records_are_rejected(api: Api, overrides: dict[str, Any]) -> None:
    me = bearer(api.signed_up())
    response = api.client.post(f"{F}/records", json=record(**overrides), headers=me)
    assert response.status_code == 422, response.text
    assert sql("SELECT id FROM financial_records") == []


def test_another_students_records_are_invisible_and_untouchable(api: Api) -> None:
    ada = bearer(api.signed_up())
    mine = api.client.post(f"{F}/records", json=record(), headers=ada).json()["id"]
    api.client.post(f"{F}/balance", json={"amount": "9000"}, headers=ada)
    admin = bearer(api.staff("boss@example.com", "admin"))

    for other in (bearer(api.signed_up("eve@example.com")), admin):
        url = f"{F}/records/{mine}"
        assert api.client.get(url, headers=other).status_code == 404
        assert api.client.patch(url, json={"amount": "1"}, headers=other).status_code == 404
        assert api.client.post(f"{url}/confirm", headers=other).status_code == 404
        assert api.client.delete(url, headers=other).status_code == 404
        assert api.client.get(f"{F}/records", headers=other).json()["total"] == 0
        assert api.client.get(f"{F}/balance", headers=other).json() is None
    assert api.client.get(f"{F}/records").status_code == 401


def test_verified_records_cannot_be_edited(api: Api) -> None:
    me = bearer(api.signed_up())
    record_id = api.client.post(f"{F}/records", json=record(), headers=me).json()["id"]
    sql("UPDATE financial_records SET verification_status = 'NOVAC_VERIFIED', source = 'novac'")
    url = f"{F}/records/{record_id}"
    assert api.client.patch(url, json={"amount": "1"}, headers=me).status_code == 409
    assert api.client.delete(url, headers=me).status_code == 409


def test_old_recurring_figures_need_updating_until_confirmed(api: Api) -> None:
    me = bearer(api.signed_up())
    record_id = api.client.post(f"{F}/records", json=record(), headers=me).json()["id"]
    sql("UPDATE financial_records SET confirmed_at = now() - interval '91 days'")
    url = f"{F}/records/{record_id}"
    assert api.client.get(url, headers=me).json()["verification_status"] == "NEEDS_UPDATE"
    summary = api.client.get(f"{F}/summary", headers=me).json()["summary"]
    assert summary["expenses"]["includes_outdated"] is True
    confirmed = api.client.post(f"{url}/confirm", headers=me).json()
    assert confirmed["verification_status"] == "USER_REPORTED"


def test_updates_are_validated_against_the_whole_record(api: Api) -> None:
    me = bearer(api.signed_up())
    end = (lagos_today() + timedelta(days=30)).isoformat()
    body = record(end_date=end)
    url = f"{F}/records/{api.client.post(f'{F}/records', json=body, headers=me).json()['id']}"
    assert api.client.patch(url, json={"frequency": "one_off"}, headers=me).status_code == 400
    assert api.client.patch(url, json={"amount": None}, headers=me).status_code == 400
    early = (lagos_today() - timedelta(days=1)).isoformat()
    assert api.client.patch(url, json={"end_date": early}, headers=me).status_code == 400
    cleared = api.client.patch(url, json={"end_date": None}, headers=me)
    assert cleared.json()["end_date"] is None


def test_record_limit(api: Api, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.modules.financial_profiles.service.MAX_RECORDS", 1)
    me = bearer(api.signed_up())
    assert api.client.post(f"{F}/records", json=record(), headers=me).status_code == 201
    assert api.client.post(f"{F}/records", json=record(), headers=me).status_code == 409


def test_from_empty_profile_to_answers(api: Api) -> None:
    me = bearer(api.signed_up())
    today = lagos_today()

    empty = api.client.get(f"{F}/summary", headers=me).json()["summary"]
    assert empty["income"] == {
        "amount": None,
        "basis": "unknown",
        "includes_estimates": False,
        "includes_outdated": False,
    }
    assert empty["available_to_save"] is None
    ask = {"amount": "5000"}
    unsure = api.client.post(f"{F}/affordability", json=ask, headers=me).json()
    assert unsure["verdict"] == "unknown"
    assert unsure["missing"] == ["balance", "regular_expenses", "commitments"]

    api.client.post(f"{F}/balance", json={"amount": "1"}, headers=me)
    api.client.post(f"{F}/balance", json={"amount": "40000"}, headers=me)  # a correction wins
    assert api.client.get(f"{F}/balance", headers=me).json()["amount"] == "40000.00"
    api.client.post(f"{F}/records", json=record(amount="500"), headers=me)
    rent = record(
        kind="commitment",
        name="Hostel",
        category="housing",
        amount="12000",
        frequency="one_off",
        start_date=(today + timedelta(days=3)).isoformat(),
    )
    api.client.post(f"{F}/records", json=rent, headers=me)

    due = api.client.get(f"{F}/upcoming?days=7", headers=me).json()
    assert (due["total"], due["items"][0]["name"]) == ("12000.00", "Hostel")

    # 40,000 - 31 x 500 - 12,000 = 12,500 to spare
    answer = api.client.post(f"{F}/affordability", json=ask, headers=me).json()
    assert (answer["verdict"], answer["lowest_balance"]) == ("affordable", "7500.00")
    prefs = {"minimum_buffer": "10000", "declared_none": ["income"]}
    assert api.client.put(f"{F}/preferences", json=prefs, headers=me).status_code == 200
    tight = api.client.post(f"{F}/affordability", json=ask, headers=me).json()
    assert tight["verdict"] == "tight"


def test_calculation_inputs_are_bounded(api: Api) -> None:
    me = bearer(api.signed_up())
    assert api.client.get(f"{F}/upcoming?days=10000", headers=me).status_code == 422
    assert api.client.get(f"{F}/summary?month=2026-13", headers=me).status_code == 422
    past = {"amount": "1", "purchase_date": "2001-01-01"}
    assert api.client.post(f"{F}/affordability", json=past, headers=me).status_code == 400
    future = {"amount": "1", "as_of": (lagos_today() + timedelta(days=2)).isoformat()}
    assert api.client.post(f"{F}/balance", json=future, headers=me).status_code == 400
