"""Default parameter priors and bounds for the optimizer.

All bounds are physiologically motivated and must be consistent with
the constraints enforced in UserParams.
"""

from __future__ import annotations

# Parameter names in optimization order
PARAM_NAMES = [
    "g_base",
    "k_ins",
    "k_ex",
    "hepatic_base",
    "abs_a",
    "abs_b",
    "w1",
]

# Default initial values
PARAM_DEFAULTS: dict[str, float] = {
    "g_base": 90.0,
    "k_ins": 0.018,
    "k_ex": 0.50,
    "hepatic_base": 0.04,
    "abs_a": 0.055,
    "abs_b": 0.012,
    "w1": 0.70,
}

# Hard bounds (lower, upper) — must agree with UserParams validators
PARAM_BOUNDS: dict[str, tuple[float, float]] = {
    "g_base": (70.0, 110.0),
    "k_ins": (1e-4, 0.15),
    "k_ex": (0.0, 3.0),
    "hepatic_base": (0.0, 0.5),
    "abs_a": (0.01, 0.30),
    "abs_b": (1e-4, 0.15),
    "w1": (0.0, 1.0),
}


def default_x0() -> list[float]:
    """Return the default initial parameter vector."""
    return [PARAM_DEFAULTS[name] for name in PARAM_NAMES]


def bounds_list() -> list[tuple[float, float]]:
    """Return bounds in the same order as PARAM_NAMES."""
    return [PARAM_BOUNDS[name] for name in PARAM_NAMES]


def params_from_vector(x: list[float]) -> dict[str, float]:
    """Convert optimizer vector to a parameter dict (includes derived w2)."""
    d = {name: val for name, val in zip(PARAM_NAMES, x)}
    d["w2"] = 1.0 - d["w1"]
    # Ensure abs_a > abs_b
    if d["abs_a"] <= d["abs_b"]:
        d["abs_a"] = d["abs_b"] * 1.01
    return d
