"""Two-phase meal absorption kernel.

The kernel shape is:
    K_meal(tau) = C * (w1_eff * tau * exp(-a_eff * tau)
                       + w2_eff * tau * exp(-b_eff * tau))

where:
  - tau   = time since meal (minutes)
  - C     = normalisation so integral equals carbs_g * glucose_per_carb
  - a_eff = fast-phase rate (adjusted for GI, fat, fiber)
  - b_eff = slow-phase rate
  - w1_eff, w2_eff = phase weights (w1_eff + w2_eff == 1)

Returns rate in mg/dL per minute.
"""

from __future__ import annotations

import math

# Approximate glucose rise per gram of carbohydrate (mg/dL / g).
# Physiologically reasonable default; individual variation captured via k_ins.
_GLUCOSE_PER_CARB_G = 1.5


def _effective_params(
    abs_a: float,
    abs_b: float,
    w1: float,
    gi_proxy: float,
    fat_g: float,
    fiber_g: float,
    protein_g: float,
    k_fat_delay: float,
    k_fiber_blunt: float,
    k_protein_smooth: float,
) -> tuple[float, float, float, float]:
    """Compute effective absorption parameters adjusted for meal macros."""
    # GI proxy speeds up fast-phase absorption
    a_eff = abs_a * (1.0 + 0.4 * gi_proxy)
    b_eff = abs_b * (1.0 + 0.15 * gi_proxy)

    # Fat delays absorption by slowing both phases
    fat_delay = 1.0 + k_fat_delay * fat_g / 50.0
    a_eff = a_eff / fat_delay
    b_eff = b_eff / fat_delay

    # Fiber blunts the fast phase
    fiber_factor = 1.0 + k_fiber_blunt * fiber_g / 10.0
    a_eff = a_eff / fiber_factor

    # Protein smooths by shifting weight from fast to slow phase
    protein_shift = k_protein_smooth * protein_g / 30.0
    w1_eff = max(0.0, min(1.0, w1 - protein_shift))
    w2_eff = 1.0 - w1_eff

    # Preserve abs_a > abs_b invariant
    if a_eff <= b_eff:
        a_eff = b_eff * 1.01

    return a_eff, b_eff, w1_eff, w2_eff


def _kernel_integral(a_eff: float, b_eff: float, w1_eff: float, w2_eff: float) -> float:
    """Integral of K_meal(tau) from 0 to infinity = w1/a^2 + w2/b^2."""
    return w1_eff / (a_eff ** 2) + w2_eff / (b_eff ** 2)


def meal_absorption_rate(
    tau: float,
    carbs_g: float,
    abs_a: float,
    abs_b: float,
    w1: float,
    w2: float,
    gi_proxy: float = 0.5,
    fat_g: float = 0.0,
    fiber_g: float = 0.0,
    protein_g: float = 0.0,
    k_fat_delay: float = 0.0,
    k_fiber_blunt: float = 0.0,
    k_protein_smooth: float = 0.0,
) -> float:
    """Return meal absorption rate (mg/dL per minute) at time tau minutes post-meal.

    Args:
        tau: Minutes since meal. Negative values return 0.
        carbs_g: Carbohydrate grams in the meal.
        abs_a: Fast-phase absorption rate parameter (> abs_b).
        abs_b: Slow-phase absorption rate parameter.
        w1: Fast-phase weight.
        w2: Slow-phase weight (w1 + w2 must equal 1).
        gi_proxy: Glycemic index proxy [0, 1].
        fat_g / fiber_g / protein_g: Macro grams for shape adjustments.
        k_fat_delay / k_fiber_blunt / k_protein_smooth: Macro sensitivity params.

    Returns:
        Rate in mg/dL per minute.
    """
    if tau < 0.0 or carbs_g <= 0.0:
        return 0.0

    a_eff, b_eff, w1_eff, w2_eff = _effective_params(
        abs_a, abs_b, w1, gi_proxy, fat_g, fiber_g, protein_g,
        k_fat_delay, k_fiber_blunt, k_protein_smooth,
    )

    raw_rate = (
        w1_eff * tau * math.exp(-a_eff * tau)
        + w2_eff * tau * math.exp(-b_eff * tau)
    )

    # Normalise so integral over [0, inf) == carbs_g * glucose_per_carb
    integral = _kernel_integral(a_eff, b_eff, w1_eff, w2_eff)
    if integral <= 0.0:
        return 0.0

    total_glucose_rise = carbs_g * _GLUCOSE_PER_CARB_G
    return (total_glucose_rise / integral) * raw_rate
