"""Hugging Face Inference Providers adapter.

Model identifiers are configured explicitly. The service does not assume a task
is supported by a model or provider.
"""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import Settings


class InferenceUnavailable(RuntimeError):
    pass


class HuggingFaceInferenceService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def _token(self) -> str:
        if not self.settings.hf_token:
            raise InferenceUnavailable("Hugging Face is not configured")
        return self.settings.hf_token.get_secret_value()

    async def infer(self, task: str, model: str | None, inputs: Any) -> Any:
        if not model:
            raise InferenceUnavailable(f"No Hugging Face model configured for {task}")
        headers = {
            "Authorization": f"Bearer {self._token()}",
            "Content-Type": "application/json",
        }
        url = f"{self.settings.hf_base_url.rstrip('/')}/models/{model}"
        try:
            async with httpx.AsyncClient(timeout=self.settings.hf_timeout_seconds) as client:
                response = await client.post(
                    url,
                    headers=headers,
                    json={"inputs": inputs},
                )
        except httpx.HTTPError as exc:
            raise InferenceUnavailable("Hugging Face inference is temporarily unavailable") from exc
        if response.status_code == 429:
            raise InferenceUnavailable("Hugging Face rate limit reached")
        if response.status_code >= 400:
            raise InferenceUnavailable("Hugging Face inference request failed")
        return response.json()

    async def embed(self, texts: list[str]) -> Any:
        return await self.infer(
            "embedding",
            self.settings.hf_model_embedding,
            texts,
        )

    async def classify(self, text: str) -> Any:
        return await self.infer(
            "classification",
            self.settings.hf_model_classification,
            text,
        )

    async def rank(self, query: str, documents: list[str]) -> Any:
        return await self.infer(
            "ranking",
            self.settings.hf_model_ranking,
            {"query": query, "documents": documents},
        )
