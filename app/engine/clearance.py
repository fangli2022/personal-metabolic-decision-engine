"""Glucose clearance (insulin-like) term.

clear_rate = k_ins * max(0, G - g_base)

Units: mg/dL per minute.
"""

from __future__ import annotations


def clearance_rate(glucose: float, g_base: float, k_ins: float) -> float:
    """Compute glucose clearance rate.

    Args:
        glucose: Current glucose in mg/dL.
        g_base: Baseline (fasting) glucose in mg/dL.
        k_ins: Insulin sensitivity parameter (> 0).

    Returns:
        Rate in mg/dL per minute (>= 0).
    """
    return k_ins * max(0.0, glucose - g_base)
