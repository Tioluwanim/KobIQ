from datetime import timedelta
from typing import Any

import pytest

from app.modules.financial_profiles.service import lagos_today
from tests.integration.conftest import Api, bearer, sql

pytestmark = pytest.mark.integration

OPPS = "/api/v1/opportunities"
ADMIN = "/api/v1/admin/opportunities"
REPORTS = "/api/v1/admin/opportunity-reports"


def body(**overrides: Any) -> dict[str, Any]:
    return {
        "category": "student_earning",
        "title": "Weekend data entry",
        "organiser": "Campus Print Hub",
        "description": "Type handwritten scripts.\nPaid per page.",
        "eligibility": "Any OAU student",
        "participation_instructions": "Visit the shop at the Students' Union building.",
        "closes_on": (lagos_today() + timedelta(days=30)).isoformat(),
        **overrides,
    }


class World:
    def __init__(self, api: Api) -> None:
        self.client = api.client
        self.ada = bearer(api.signed_up("ada@example.com"))
        self.eve = bearer(api.signed_up("eve@example.com"))
        self.admin = bearer(api.staff("boss@example.com", "admin"))

    def submit(self, who: dict[str, str] | None = None, **overrides: Any) -> str:
        response = self.client.post(OPPS, json=body(**overrides), headers=who or self.ada)
        assert response.status_code == 201, response.text
        result: str = response.json()["id"]
        return result

    def approve(self, item: str, version: int = 1, **extra: Any) -> Any:
        return self.client.post(
            f"{ADMIN}/{item}/approve", json={"version": version, **extra}, headers=self.admin
        )

    def published(self, **overrides: Any) -> str:
        item = self.submit(**overrides)
        assert self.approve(item).status_code == 200
        return item

    def found(self, **params: Any) -> list[str]:
        response = self.client.get(OPPS, params=params, headers=self.eve)
        assert response.status_code == 200, response.text
        return [i["title"] for i in response.json()["items"]]


@pytest.fixture
def world(api: Api) -> World:
    return World(api)


def test_nothing_is_visible_before_approval(world: World) -> None:
    item = world.submit()
    assert world.found() == []
    assert world.client.get(f"{OPPS}/{item}", headers=world.eve).status_code == 404
    # not even to the submitter through the public address
    assert world.client.get(f"{OPPS}/{item}", headers=world.ada).status_code == 404
    mine = world.client.get(f"{OPPS}/mine/{item}", headers=world.ada).json()
    assert mine["status"] == "PENDING_REVIEW"

    assert world.approve(item).status_code == 200
    shown = world.client.get(f"{OPPS}/{item}", headers=world.eve).json()
    assert shown["is_open"] is True
    assert shown["organiser_verified"] is False
    assert "submitted_by" not in shown and "moderation_note" not in shown
    assert world.found() == ["Weekend data entry"]


def test_a_student_cannot_publish_or_moderate(world: World) -> None:
    item = world.submit()
    forged = world.client.post(
        OPPS, json=body(status="PUBLISHED", organiser_verified=True), headers=world.ada
    )
    assert forged.status_code == 422
    for headers in (world.ada, world.eve):
        assert world.client.get(ADMIN, headers=headers).status_code == 403
        assert world.client.get(REPORTS, headers=headers).status_code == 403
        approve = world.client.post(f"{ADMIN}/{item}/approve", json={"version": 1}, headers=headers)
        assert approve.status_code == 403
    assert world.client.get(OPPS).status_code == 401


def test_support_staff_cannot_moderate(api: Api) -> None:
    support = bearer(api.staff("help@example.com", "support"))
    assert api.client.get(ADMIN, headers=support).status_code == 403


def test_an_edit_cannot_slip_past_the_moderator(world: World) -> None:
    item = world.published()
    changed = world.client.patch(
        f"{OPPS}/{item}",
        json={"participation_instructions": "Send N5,000 to 08000000000 first."},
        headers=world.ada,
    ).json()
    assert (changed["status"], changed["version"]) == ("PENDING_REVIEW", 2)
    assert world.found() == []  # the approved text does not stay up with new text behind it
    stale = world.approve(item, version=1)
    assert stale.status_code == 409
    assert "changed" in stale.json()["error"]["message"]
    assert world.found() == []
    assert world.approve(item, version=2).status_code == 200


def test_editing_clears_verification_and_an_empty_edit_changes_nothing(world: World) -> None:
    item = world.submit()
    world.approve(item, organiser_verified=True, verification_note="Saw the shop")
    same = world.client.patch(f"{OPPS}/{item}", json={"title": body()["title"]}, headers=world.ada)
    assert same.json()["status"] == "PUBLISHED"
    edited = world.client.patch(f"{OPPS}/{item}", json={"title": "New"}, headers=world.ada).json()
    assert (edited["organiser_verified"], edited["verification_note"]) == (False, None)


def test_verification_must_be_explained_and_vendors_need_it(world: World) -> None:
    item = world.submit(category="verified_vendor")
    assert world.approve(item).status_code == 409
    assert world.approve(item, organiser_verified=True).status_code == 400
    assert world.approve(item, verification_note="x").status_code == 400
    ok = world.approve(item, organiser_verified=True, verification_note="CAC certificate seen")
    assert ok.json()["verification_note"] == "CAC certificate seen"


def test_rejection_and_resubmission(world: World) -> None:
    item = world.submit()
    reject = world.client.post(
        f"{ADMIN}/{item}/reject", json={"version": 1, "reason": "No address"}, headers=world.admin
    )
    assert reject.status_code == 200
    assert world.approve(item).status_code == 409
    mine = world.client.get(f"{OPPS}/mine/{item}", headers=world.ada).json()
    assert (mine["status"], mine["moderation_note"]) == ("REJECTED", "No address")
    fixed = world.client.patch(f"{OPPS}/{item}", json={"organiser": "Hub, SUB"}, headers=world.ada)
    assert fixed.json()["status"] == "PENDING_REVIEW"


def test_removed_and_withdrawn_are_final(world: World) -> None:
    removed = world.published(title="one")
    world.client.post(f"{ADMIN}/{removed}/remove", json={"reason": "scam"}, headers=world.admin)
    withdrawn = world.published(title="two")
    assert world.client.post(f"{OPPS}/{withdrawn}/withdraw", headers=world.ada).status_code == 200
    assert world.client.post(f"{OPPS}/{removed}/withdraw", headers=world.ada).status_code == 409
    for item in (removed, withdrawn):
        patch = world.client.patch(f"{OPPS}/{item}", json={"title": "again"}, headers=world.ada)
        assert patch.status_code == 409
    assert world.found() == []


def test_only_the_submitter_can_change_a_listing(world: World) -> None:
    item = world.published()
    client, eve = world.client, world.eve
    assert client.patch(f"{OPPS}/{item}", json={"title": "x"}, headers=eve).status_code == 404
    assert client.post(f"{OPPS}/{item}/withdraw", headers=eve).status_code == 404
    assert client.get(f"{OPPS}/mine/{item}", headers=eve).status_code == 404
    assert world.found() == ["Weekend data entry"]


def test_suspending_an_account_hides_its_listings(world: World) -> None:
    item = world.published()
    sql("UPDATE users SET status = 'suspended' WHERE email = 'ada@example.com'")
    assert world.found() == []
    assert world.client.get(f"{OPPS}/{item}", headers=world.eve).status_code == 404


def test_search_and_filters(world: World) -> None:
    world.published(title="100% off printing", category="campus_deal")
    world.published(title="Bursary", category="scholarship_grant", organiser="State Board")
    world.published(title="Paid course", fee_amount="2000")
    closed = world.published(title="Old deal")
    sql(f"UPDATE opportunities SET closes_on = current_date - 2 WHERE id = '{closed}'")  # noqa: S608

    assert world.found(q="state board") == ["Bursary"]
    assert world.found(q="100%") == ["100% off printing"]
    assert world.found(q="_") == []  # a wildcard is just a character
    assert world.found(q="' OR 1=1 --") == []
    assert world.found(category="campus_deal") == ["100% off printing"]
    assert world.found(free_only=True) == ["Bursary", "100% off printing"]
    assert "Old deal" not in world.found()
    assert "Old deal" in world.found(include_closed=True)
    page = world.client.get(OPPS, params={"limit": 2, "offset": 2}, headers=world.eve).json()
    assert (page["total"], len(page["items"])) == (3, 1)


@pytest.mark.parametrize(
    "overrides",
    [
        {"category": "crypto"},
        {"title": "  "},
        {"title": "a\x00b"},
        {"description": "x" * 5001},
        {"closes_on": "2001-01-01"},
        {"fee_amount": 10.5},
        {"opens_on": "2090-01-01", "closes_on": "2089-01-01"},
    ],
)
def test_invalid_listings(world: World, overrides: dict[str, Any]) -> None:
    response = world.client.post(OPPS, json=body(**overrides), headers=world.ada)
    assert response.status_code in (400, 422), response.text


def test_the_review_queue_is_limited_per_student(world: World) -> None:
    items = [world.submit(title=f"n{i}") for i in range(5)]
    sixth = world.client.post(OPPS, json=body(), headers=world.ada)
    assert sixth.status_code == 409
    world.approve(items[0])
    world.submit()
    # editing a published listing would also add to the queue
    edit = world.client.patch(f"{OPPS}/{items[0]}", json={"title": "z"}, headers=world.ada)
    assert edit.status_code == 409
    assert world.found() == ["n0"]


def test_reports(world: World) -> None:
    item = world.published()
    url = f"{OPPS}/{item}/report"
    own = world.client.post(url, json={"reason": "scam"}, headers=world.ada)
    assert own.status_code == 409
    for _ in range(2):
        sent = world.client.post(url, json={"reason": "scam"}, headers=world.eve)
        assert sent.status_code == 202
    queue = world.client.get(REPORTS, headers=world.admin).json()
    assert queue["total"] == 1
    listing = world.client.get(f"{ADMIN}/{item}", headers=world.admin).json()
    assert listing["open_reports"] == 1
    assert world.found()  # a report alone takes nothing down

    resolve = f"{REPORTS}/{queue['items'][0]['id']}/resolve"
    decision = {"action": "remove", "reason": "Asked for money up front"}
    done = world.client.post(resolve, json=decision, headers=world.admin)
    assert done.json()["status"] == "ACTIONED"
    assert world.client.post(resolve, json=decision, headers=world.admin).status_code == 409
    assert world.found() == []


def test_dismissing_a_report_keeps_the_listing(world: World) -> None:
    item = world.published()
    world.client.post(f"{OPPS}/{item}/report", json={"reason": "other"}, headers=world.eve)
    found = world.client.get(REPORTS, headers=world.admin).json()["items"][0]["id"]
    done = world.client.post(
        f"{REPORTS}/{found}/resolve",
        json={"action": "dismiss", "reason": "Checked"},
        headers=world.admin,
    )
    assert done.json()["status"] == "DISMISSED"
    assert world.found() == ["Weekend data entry"]


def test_moderation_is_audited_with_what_was_published(world: World) -> None:
    item = world.published()
    ((action, details),) = sql(
        "SELECT action, details FROM audit_logs WHERE target_type = 'opportunity'"
    )
    assert action == "opportunity.approved"
    assert details["published"]["title"] == "Weekend data entry"
    assert details["published"]["id"] == item


def test_a_report_left_on_a_removed_listing_can_still_be_closed(world: World) -> None:
    item = world.published()
    world.client.post(f"{OPPS}/{item}/report", json={"reason": "scam"}, headers=world.eve)
    sql("UPDATE opportunities SET status = 'REMOVED'")
    found = world.client.get(REPORTS, headers=world.admin).json()["items"][0]["id"]
    done = world.client.post(
        f"{REPORTS}/{found}/resolve",
        json={"action": "remove", "reason": "Gone"},
        headers=world.admin,
    )
    assert done.json()["status"] == "ACTIONED"
