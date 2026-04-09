"""Exercise glucose-lowering term.

exercise_rate = k_ex * intensity * shape(t_relative)

Shape:
  - Ramp up linearly during the first min(10, duration) minutes.
  - Flat at 1.0 for the remainder of the active window.
  - Exponential decay tail for 30 minutes after exercise ends.

Units: mg/dL per minute.
"""

from __future__ import annotations

import math

_RAMP_DURATION_MIN = 10.0
_TAIL_DURATION_MIN = 30.0
_TAIL_DECAY_TAU = 10.0  # decay time constant (minutes)


def exercise_shape(t_relative: float, duration_min: int) -> float:
    """Unitless shape multiplier in [0, 1] for exercise effect.

    Args:
        t_relative: Minutes since exercise start (may be negative).
        duration_min: Duration of exercise in minutes.

    Returns:
        Shape factor in [0, 1].
    """
    if t_relative < 0.0:
        return 0.0

    ramp_end = min(_RAMP_DURATION_MIN, float(duration_min))

    if t_relative <= ramp_end:
        # Linear ramp from 0 → 1
        return t_relative / ramp_end if ramp_end > 0 else 1.0
    elif t_relative <= duration_min:
        # Full effect during active window
        return 1.0
    else:
        # Exponential tail after exercise ends
        decay_t = t_relative - duration_min
        if decay_t >= _TAIL_DURATION_MIN:
            return 0.0
        return math.exp(-decay_t / _TAIL_DECAY_TAU)


def exercise_rate(
    t_relative: float,
    duration_min: int,
    intensity: float,
    k_ex: float,
) -> float:
    """Compute exercise glucose-lowering rate.

    Args:
        t_relative: Minutes since exercise start.
        duration_min: Duration of exercise bout in minutes.
        intensity: Exercise intensity in [0, 1].
        k_ex: Exercise sensitivity parameter (>= 0).

    Returns:
        Rate in mg/dL per minute (>= 0).
    """
    shape = exercise_shape(t_relative, duration_min)
    return k_ex * intensity * shape
