"""Neutral types owned by the financial profile domain."""

from enum import StrEnum


class Kind(StrEnum):
    INCOME = "income"
    EXPENSE = "expense"
    COMMITMENT = "commitment"


class Frequency(StrEnum):
    ONE_OFF = "one_off"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"
