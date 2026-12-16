"""Groq-backed OpenAI-compatible LLM service.

This service only explains and summarizes deterministic KobIQ results. It has no
payment tools or account mutation tools.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx

from app.core.config import Settings


class LLMUnavailable(RuntimeError):
    pass


class GroqChatService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @property
    def configured(self) -> bool:
        return self.settings.groq_api_key is not None

    def _headers(self) -> dict[str, str]:
        if not self.settings.groq_api_key:
            raise LLMUnavailable("Groq is not configured")
        return {
            "Authorization": f"Bearer {self.settings.groq_api_key.get_secret_value()}",
            "Content-Type": "application/json",
        }

    async def chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.2,
    ) -> dict[str, Any]:
        if not self.configured:
            raise LLMUnavailable("Groq is not configured")
        payload = {
            "model": self.settings.groq_model,
            "messages": messages,
            "temperature": temperature,
        }
        try:
            async with httpx.AsyncClient(
                base_url=self.settings.groq_base_url.rstrip("/") + "/",
                timeout=self.settings.groq_timeout_seconds,
            ) as client:
                response = await client.post(
                    "chat/completions",
                    headers=self._headers(),
                    json=payload,
                )
        except httpx.HTTPError as exc:
            raise LLMUnavailable("Groq inference is temporarily unavailable") from exc
        if response.status_code == 429:
            raise LLMUnavailable("Groq rate limit reached")
        if response.status_code >= 400:
            raise LLMUnavailable("Groq inference request failed")
        body = response.json()
        if not isinstance(body, dict):
            raise LLMUnavailable("Groq returned an unexpected response")
        return body

    async def stream(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.2,
    ) -> AsyncIterator[str]:
        if not self.configured:
            raise LLMUnavailable("Groq is not configured")
        payload = {
            "model": self.settings.groq_model,
            "messages": messages,
            "temperature": temperature,
            "stream": True,
        }
        try:
            async with httpx.AsyncClient(
                base_url=self.settings.groq_base_url.rstrip("/") + "/",
                timeout=self.settings.groq_timeout_seconds,
            ) as client, client.stream(
                "POST",
                "chat/completions",
                headers=self._headers(),
                json=payload,
            ) as response:
                if response.status_code == 429:
                    raise LLMUnavailable("Groq rate limit reached")
                if response.status_code >= 400:
                    raise LLMUnavailable("Groq inference request failed")
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line.removeprefix("data:").strip()
                    if data == "[DONE]":
                        break
                    try:
                        event = json.loads(data)
                    except json.JSONDecodeError:
                        continue
                    choices = event.get("choices") if isinstance(event, dict) else None
                    if not choices:
                        continue
                    delta = choices[0].get("delta") or {}
                    content = delta.get("content")
                    if content:
                        yield content
        except httpx.HTTPError as exc:
            raise LLMUnavailable("Groq inference is temporarily unavailable") from exc
