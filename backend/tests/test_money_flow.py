"""Opt-in PostgreSQL test: external transaction rollback, no schema resets or network providers."""

import os
from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.api.dependencies import get_session
from app.modules.activity import routes as activity
from app.modules.auth.dependencies import Principal, get_principal
from app.modules.bank_connections import routes as banks
from app.modules.bank_connections import service as mono
from app.modules.intelligence.storage.models import IntelligenceGuardianAssessment
from app.modules.payments import receiving
from app.modules.payments import routes as payments
from app.modules.payments import service as novac
from app.modules.payments.models import DurableJob
from app.modules.payments.webhooks import novac as webhook
from app.modules.users.models import User
from scripts.payment_worker import refresh_insights
from tests.conftest import TEST_DATABASE_URL, make_settings


@pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"), reason="requires migrated isolated PostgreSQL"
)
async def test_connected_flow(monkeypatch: pytest.MonkeyPatch) -> None:
    engine = create_async_engine(TEST_DATABASE_URL)
    try:
        async with engine.connect() as connection:
            await connection.begin()
            async with AsyncSession(
                bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
            ) as db:
                user = User(
                    email=f"{uuid4()}@example.org",
                    password_hash="unused",
                    first_name="Ada",
                    last_name="Test",
                    phone_number="+2348000000000",
                )
                db.add(user)
                await db.commit()
                app = FastAPI()
                app.state.settings = make_settings(
                    novac_webhook_allowed_ips=["127.0.0.1"],
                    novac_receiving_enabled=True,
                    novac_public_key="fixture",
                    novac_secret_key="fixture",
                    mono_enabled=True,
                    mono_public_key="fixture",
                    mono_secret_key="fixture",
                )
                for module in (activity, banks, payments, webhook):
                    app.include_router(module.router)
                app.dependency_overrides[get_session] = lambda: db
                app.dependency_overrides[get_principal] = lambda: Principal(
                    user=user, session_id=uuid4()
                )
                bank = AsyncMock()
                pay = AsyncMock()
                monkeypatch.setattr(mono, "_mono_client", lambda _: bank)
                monkeypatch.setattr(novac, "adapter_for", lambda _: pay)
                monkeypatch.setattr(receiving, "adapter_for", lambda _: pay)
                pay.virtual_account_banks.return_value = [{"bankCode": "01", "bankName": "Test"}]
                pay.create_virtual_account.return_value = {
                    "status": "PENDING",
                    "reference": f"KOBIQ-{user.id}",
                    "bankCode": "01",
                }
                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as client:
                    for _ in range(2):
                        result = await client.post(
                            "/payments/receiving/accounts",
                            json={
                                "bank_code": "01",
                                "account_name": "Ada Test",
                                "first_name": "Ada",
                                "last_name": "Test",
                                "email": user.email,
                            },
                        )
                        assert result.json()["status"] == "PENDING"
                    pay.create_virtual_account.assert_awaited_once()
                    headers = {"Idempotency-Key": str(uuid4())}

                    async def create():
                        return (
                            await client.post(
                                "/payments",
                                headers=headers,
                                json={"amount": "100.00", "description": "Books"},
                            )
                        ).json()["id"]

                    oid = await create()
                    assert await create() == oid

                    async def initiate(**kwargs):
                        return {
                            "transactionReference": kwargs["transaction_reference"],
                            "paymentRedirectUrl": "https://example.org/test",
                        }

                    pay.initiate.side_effect = initiate
                    ref = (await client.post(f"/payments/{oid}/initiate")).json()[
                        "transaction_reference"
                    ]
                    pay.verify.return_value = {
                        "transactionReference": ref,
                        "amount": "100",
                        "currency": "NGN",
                        "status": "successful",
                    }
                    for _ in range(2):
                        assert (await client.post(f"/payments/{oid}/verify")).json()[
                            "status"
                        ] == "SUCCEEDED"
                    jobs = list(
                        await db.scalars(
                            select(DurableJob).where(
                                DurableJob.job_type == "INTELLIGENCE_TWIN_REFRESH",
                                DurableJob.payload["user_id"].astext == str(user.id),
                            )
                        )
                    )
                    assert len(jobs) == 1
                    await refresh_insights(db, jobs[0])
                    assessment = await db.scalar(
                        select(IntelligenceGuardianAssessment).where(
                            IntelligenceGuardianAssessment.user_id == user.id
                        )
                    )
                    assert assessment.classification == "UNKNOWN"
                    uid = user.id
                    for _ in range(2):
                        notice = await client.post(
                            "/webhooks/novac",
                            json={"data": {"transactionReference": ref, "status": "successful"}},
                        )
                        assert notice.status_code == 200
                    await db.refresh(user)
                    assert (
                        len(
                            list(
                                await db.scalars(
                                    select(DurableJob).where(
                                        DurableJob.job_type == "PAYMENT_VERIFY",
                                        DurableJob.payload["user_id"].astext == str(uid),
                                    )
                                )
                            )
                        )
                        == 2
                    )
                    bank.exchange_code.return_value = {"id": str(uuid4())}
                    bank.get_account.return_value = {"balance": 10100, "currency": "NGN"}
                    debit = {
                        "id": "tx1",
                        "amount": 10000,
                        "type": "debit",
                        "reference": ref,
                        "date": "2026-10-12T12:00:00Z",
                    }
                    bank.get_transactions.return_value = {
                        "data": [debit, debit, {**debit, "id": "tx2", "type": "credit"}]
                    }
                    cid = (
                        await client.post(
                            "/bank-connections/start", json={"consent_accepted": True}
                        )
                    ).json()["connection_id"]
                    done = await client.post(
                        "/bank-connections/complete", json={"connection_id": cid, "code": "fixture"}
                    )
                    assert done.json()["status"] == "CONNECTED"
                    bank.get_account.return_value = {"balance": 99, "currency": "NGN"}
                    assert (await client.post(f"/bank-connections/{cid}/sync")).json()[
                        "imported"
                    ] == 0
                    assert Decimal(
                        (await client.get("/bank-connections")).json()[0]["accounts"][0][
                            "balance_available"
                        ]
                    ) == Decimal("0.99")
                    feed = (await client.get("/activity")).json()
                    assert feed["total"] == 2
                    assert {a["direction"] for a in feed["items"]} == {"DEBIT", "CREDIT"}
                    assert (await client.get("/activity?q=books")).json()["items"][0][
                        "bank_observed"
                    ]
                    await client.post(f"/bank-connections/{cid}/disconnect")
                    assert (await client.get("/activity")).json()["total"] == 1
            await connection.rollback()
    finally:
        await engine.dispose()
