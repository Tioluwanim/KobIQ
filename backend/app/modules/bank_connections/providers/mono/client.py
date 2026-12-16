from __future__ import annotations

import hmac
from typing import Any

import httpx

from app.core.exceptions import ServiceUnavailableError


class ReconnectRequired(ServiceUnavailableError):
    pass


class MonoClient:
    def __init__(self, *, secret_key: str, base_url: str, timeout: float):
        self.secret_key = secret_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _headers(self) -> dict[str, str]:
        # Mono docs historically use mono-sec-key; keep header name isolated here.
        return {
            "accept": "application/json",
            "content-type": "application/json",
            "mono-sec-key": self.secret_key,
        }

    async def exchange_code(self, code: str) -> dict[str, Any]:
        url = f"{self.base_url}/account/auth"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(url, headers=self._headers(), json={"code": code})
        except httpx.HTTPError as exc:
            raise ServiceUnavailableError("Mono connection could not be completed") from exc
        if resp.status_code >= 400:
            raise ServiceUnavailableError("Mono rejected the connection request")
        data = resp.json()
        return data if isinstance(data, dict) else {}

    async def get_account(self, account_id: str) -> dict[str, Any]:
        url = f"{self.base_url}/accounts/{account_id}"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.get(url, headers=self._headers())
        except httpx.HTTPError as exc:
            raise ServiceUnavailableError("Mono account details could not be retrieved") from exc
        if resp.status_code in {404, 410}:
            raise ReconnectRequired(
                "Bank connection no longer available. Reconnect with fresh consent."
            )
        if resp.status_code >= 400:
            raise ServiceUnavailableError("Mono account details are unavailable")
        data = resp.json()
        return data if isinstance(data, dict) else {}

    async def get_transactions(
        self, account_id: str, *, page: int = 1, limit: int = 50
    ) -> dict[str, Any]:
        # Endpoint/shape may vary by Mono API version; adapter normalizes defensively.
        url = f"{self.base_url}/accounts/{account_id}/transactions"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.get(
                    url,
                    headers=self._headers(),
                    params={"page": page, "paginate": "true", "limit": limit},
                )
        except httpx.HTTPError as exc:
            raise ServiceUnavailableError("Mono transactions could not be retrieved") from exc
        if resp.status_code >= 400:
            raise ServiceUnavailableError("Mono transactions are unavailable")
        data = resp.json()
        return data if isinstance(data, dict) else {}

    async def unlink(self, account_id: str) -> None:
        url = f"{self.base_url}/accounts/{account_id}/unlink"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(url, headers=self._headers(), json={})
        except httpx.HTTPError as exc:
            raise ServiceUnavailableError("Mono unlink could not be completed") from exc
        if resp.status_code >= 400:
            raise ServiceUnavailableError("Mono unlink failed")


def verify_mono_webhook_signature(
    raw_body: bytes, provided: str | None, secret: str | None
) -> bool:
    if not secret or not provided:
        return False
    del raw_body
    return hmac.compare_digest(provided.strip(), secret.strip())
