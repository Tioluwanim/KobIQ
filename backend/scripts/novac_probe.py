"""Sandbox probe: answers the Novac questions that the docs leave open.

Uses TEST keys only. This is a diagnostic, not the payment adapter.

    export NOVAC_PUBLIC_KEY=nc_testpk_...  NOVAC_SECRET_KEY=nc_testsk_...
    uv run python -m scripts.novac_probe start --email you@example.com
    uv run python -m scripts.novac_probe verify <reference>      # after paying
"""

import argparse
import json
import os
import uuid
from typing import Any

import httpx

from app.core.logging import redact

BASE_URL = "https://api.novacpayment.com/api/v1/"
AMOUNT = 100  # expected to show as NGN 100.00, the minimum the official plugin enforces


def load_keys(env: dict[str, str]) -> tuple[str, str]:
    public = env.get("NOVAC_PUBLIC_KEY") or env.get("NOVAC_TEST_KEY", "")
    secret = env.get("NOVAC_SECRET_KEY", "")
    if not public.startswith("nc_testpk_") or not secret.startswith("nc_testsk_"):
        raise SystemExit("Set NOVAC_PUBLIC_KEY and NOVAC_SECRET_KEY to TEST keys (nc_test...)")
    return public, secret


def call(client: httpx.Client, label: str, method: str, path: str, key: str, **kwargs: Any) -> None:
    response = client.request(method, path, headers={"Authorization": f"Bearer {key}"}, **kwargs)
    try:
        body: Any = response.json()
    except ValueError:
        body = response.text[:500]
    print(f"\n== {label}\nHTTP {response.status_code}")
    print(json.dumps(redact(body), indent=2))


def start(client: httpx.Client, public: str, secret: str, email: str) -> str:
    reference = f"KBQPROBE{uuid.uuid4().hex[:20]}"
    payload = {
        "transactionReference": reference,
        "amount": AMOUNT,
        "currency": "NGN",
        "checkoutCustomerData": {"email": email, "firstName": "Test", "lastName": "Student"},
    }
    call(client, "initiate (public key)", "POST", "initiate", public, json=payload)
    call(client, "initiate AGAIN, same reference", "POST", "initiate", public, json=payload)
    path = f"checkout/{reference}/verify"
    call(client, "verify unpaid (secret key)", "GET", path, secret)
    call(client, "verify unpaid (public key): provider behavior observed", "GET", path, public)
    print(f"\nReference: {reference}")
    print("Open paymentRedirectUrl, note the amount shown, pay with a test card, then verify.")
    return reference


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("start").add_argument("--email", required=True)
    commands.add_parser("verify").add_argument("reference")
    args = parser.parse_args(argv)

    public, secret = load_keys(dict(os.environ))
    with httpx.Client(base_url=BASE_URL, timeout=20) as client:
        if args.command == "start":
            start(client, public, secret, args.email)
        else:
            path = f"checkout/{args.reference}/verify"
            call(client, "verify (secret key)", "GET", path, secret)


if __name__ == "__main__":
    main()
