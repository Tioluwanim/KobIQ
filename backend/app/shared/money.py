"""Money is Decimal naira with two places. Floating-point numbers are refused at the edge."""

from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated

from pydantic import BeforeValidator, Field

CURRENCY = "NGN"
ZERO = Decimal("0.00")
_KOBO = Decimal("0.01")
MAX_AMOUNT = Decimal("999999999.99")


def quantize(value: Decimal) -> Decimal:
    return value.quantize(_KOBO, rounding=ROUND_HALF_UP)


def _exact_input(value: object) -> object:
    # A JSON number with a fraction has already been through binary floating point.
    if isinstance(value, float | bool):
        raise ValueError('Send amounts as strings, for example "1500.50", or whole numbers')
    return value


Amount = Annotated[
    Decimal,
    BeforeValidator(_exact_input),
    Field(gt=0, le=MAX_AMOUNT, max_digits=11, decimal_places=2),
]
NonNegativeAmount = Annotated[
    Decimal,
    BeforeValidator(_exact_input),
    Field(ge=0, le=MAX_AMOUNT, max_digits=11, decimal_places=2),
]
