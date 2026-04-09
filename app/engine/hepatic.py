"""Hepatic glucose production term.

For v1: hepatic_rate = hepatic_base (constant basal production).

Units: mg/dL per minute.
"""

from __future__ import annotations


def hepatic_rate(hepatic_base: float) -> float:
    """Return constant hepatic glucose production rate.

    Args:
        hepatic_base: Basal hepatic glucose production rate (>= 0).

    Returns:
        Rate in mg/dL per minute.
    """
    return hepatic_base
