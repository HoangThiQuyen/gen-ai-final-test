"""Is a version in force on a given date? Same rule as the search filter (_VERSION_FILTER):
effective_from <= as_of < effective_to (effective_to NULL = open-ended)."""

from datetime import date
from typing import Literal

InForce = Literal["current", "expired", "future"]


def in_force(effective_from: date, effective_to: date | None, as_of: date) -> InForce:
    if effective_from > as_of:
        return "future"
    if effective_to is not None and effective_to <= as_of:
        return "expired"
    return "current"
