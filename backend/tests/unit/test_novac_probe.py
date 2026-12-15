import json

import httpx
import pytest

from scripts.novac_probe import BASE_URL, load_keys, start

PUBLIC = "nc_testpk_abcdefghijklmnop"
SECRET = "nc_testsk_abcdefghijklmnop"


@pytest.mark.parametrize(
    ("public", "secret"),
    [("nc_livepk_x", SECRET), (PUBLIC, "nc_livesk_x"), (SECRET, PUBLIC), ("", "")],
)
def test_only_test_keys_are_accepted(public: str, secret: str) -> None:
    with pytest.raises(SystemExit):
        load_keys({"NOVAC_PUBLIC_KEY": public, "NOVAC_SECRET_KEY": secret})


def test_probe_sends_documented_requests_and_hides_keys(capsys: pytest.CaptureFixture[str]) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"data": {"publicKey": PUBLIC, "note": SECRET}})

    with httpx.Client(base_url=BASE_URL, transport=httpx.MockTransport(handler)) as client:
        reference = start(client, PUBLIC, SECRET, "a@example.com")

    assert 16 <= len(reference) <= 50
    assert [(r.method, r.url.path, r.headers["Authorization"]) for r in seen] == [
        ("POST", "/api/v1/initiate", f"Bearer {PUBLIC}"),
        ("POST", "/api/v1/initiate", f"Bearer {PUBLIC}"),
        ("GET", f"/api/v1/checkout/{reference}/verify", f"Bearer {SECRET}"),
        ("GET", f"/api/v1/checkout/{reference}/verify", f"Bearer {PUBLIC}"),
    ]
    assert json.loads(seen[0].content)["amount"] == 100
    output = capsys.readouterr().out
    assert PUBLIC not in output
    assert SECRET not in output
