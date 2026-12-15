"""Clients send one key per intended action and reuse it when they retry."""

from typing import Annotated

from fastapi import Header

IdempotencyKey = Annotated[
    str,
    Header(
        alias="Idempotency-Key",
        min_length=16,
        max_length=64,
        pattern=r"^[A-Za-z0-9_-]+$",
        description="A new random value (such as a UUID) per action; reuse it on retry",
    ),
]
