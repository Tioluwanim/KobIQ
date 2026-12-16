"""Dedicated Novac HTTP adapter. It performs no payment state transitions."""

from decimal import Decimal
from typing import Any

import httpx


class NovacError(RuntimeError):
    pass


class NovacAdapter:
    def __init__(
        self,
        public_key: str,
        secret_key: str,
        base_url: str,
        timeout: float,
    ) -> None:
        self.public_key = public_key
        self.secret_key = secret_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    async def initiate(
        self,
        *,
        transaction_reference: str,
        amount: Decimal,
        redirect_url: str,
        email: str,
        first_name: str,
        last_name: str,
        phone_number: str,
        description: str,
    ) -> dict[str, Any]:
        payload = {
            "transactionReference": transaction_reference,
            "amount": float(amount),
            "currency": "NGN",
            "redirectUrl": redirect_url,
            "checkoutCustomerData": {
                "email": email,
                "firstName": first_name,
                "lastName": last_name,
                "phoneNumber": phone_number,
            },
            "checkoutCustomizationData": {"paymentDescription": description},
        }
        async with httpx.AsyncClient(
            base_url=f"{self.base_url}/api/v1/",
            timeout=self.timeout,
        ) as client:
            response = await client.post(
                "initiate", headers={"Authorization": f"Bearer {self.public_key}"}, json=payload
            )
        if response.status_code >= 400:
            raise NovacError("Novac checkout initiation failed")
        body = response.json()
        data = body.get("data") if isinstance(body, dict) else None
        if not isinstance(data, dict):
            raise NovacError("Novac returned an unexpected checkout response")
        return data

    async def verify(self, transaction_reference: str) -> dict[str, Any]:
        async with httpx.AsyncClient(
            base_url=f"{self.base_url}/api/v1/",
            timeout=self.timeout,
        ) as client:
            response = await client.get(
                f"checkout/{transaction_reference}/verify",
                headers={"Authorization": f"Bearer {self.secret_key}"},
            )
        if response.status_code >= 400:
            raise NovacError("Novac verification request failed")
        body = response.json()
        if not isinstance(body, dict):
            raise NovacError("Novac returned an unexpected verification response")
        data = body.get("data")
        return data if isinstance(data, dict) else body

    async def virtual_account_banks(self, currency: str = "NGN") -> list[dict[str, Any]]:
        async with httpx.AsyncClient(
            base_url=f"{self.base_url}/api/v1/",
            timeout=self.timeout,
        ) as client:
            response = await client.get(
                "virtual-accounts/bank-list",
                headers={"Authorization": f"Bearer {self.secret_key}"},
                params={"currency": currency},
            )
        if response.status_code >= 400:
            raise NovacError("Novac virtual-account bank lookup failed")
        body = response.json()
        data = body.get("data") if isinstance(body, dict) else None
        return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []

    async def create_virtual_account(
        self,
        *,
        reference: str,
        account_name: str,
        bank_code: str,
        first_name: str,
        last_name: str,
        email: str,
        account_type: str = "reserved",
        amount: Decimal | None = None,
        expiry_in_minutes: int | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "reference": reference,
            "accountType": account_type,
            "accountName": account_name,
            "bankCode": bank_code,
            "firstName": first_name,
            "lastName": last_name,
            "customerEmail": email,
        }
        if amount is not None:
            payload["amount"] = float(amount)
        if expiry_in_minutes is not None:
            payload["expiryInMinutes"] = expiry_in_minutes
        async with httpx.AsyncClient(
            base_url=f"{self.base_url}/api/v1/",
            timeout=self.timeout,
        ) as client:
            response = await client.post(
                "virtual-account",
                headers={"Authorization": f"Bearer {self.secret_key}"},
                json=payload,
            )
        if response.status_code >= 400:
            raise NovacError("Novac virtual-account creation failed")
        body = response.json()
        data = body.get("data") if isinstance(body, dict) else None
        if not isinstance(data, dict):
            raise NovacError("Novac returned an unexpected virtual-account response")
        return data

    async def initiate_refund(
        self, reference: str, amount: Decimal | None = None
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"reference": reference}
        if amount is not None:
            payload["amount"] = str(amount)
        async with httpx.AsyncClient(
            base_url=f"{self.base_url}/api/v1/",
            timeout=self.timeout,
        ) as client:
            response = await client.post(
                "refund" if amount is None else "partial-refund",
                headers={"Authorization": f"Bearer {self.secret_key}"},
                json=payload,
            )
        if response.status_code >= 400:
            raise NovacError("Novac refund initiation failed")
        body = response.json()
        data = body.get("data") if isinstance(body, dict) else None
        return data if isinstance(data, dict) else body
