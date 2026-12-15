"""Transfer characteristic model for N-channel JFET (Shockley equation).

Units convention (used consistently across the project):
- ID, IDSS: mA
- VGS, VP, VDD, VDS: V
- RD, RS: kOhm
Because mA * kOhm = V, voltage calculations are numerically consistent.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TransferPoint:
    vgs_v: float
    id_mA: float
    status: str
    message: str


def validate_jfet_params(idss_mA: float, vp_V: float) -> None:
    """Validate device parameters for this lab's N-channel convention."""
    if idss_mA <= 0:
        raise ValueError(f"IDSS must be > 0 mA, got {idss_mA}")
    if vp_V >= 0:
        raise ValueError(
            f"VP (VGS(off)) must be < 0 V for N-channel convention in this lab, got {vp_V}"
        )


def shockley_id(idss_mA: float, vp_V: float, vgs_V: float) -> TransferPoint:
    """Calculate drain current using Shockley equation.

    ID = IDSS * (1 - VGS/VP)^2 for VP <= VGS <= 0
    ID = 0 (cutoff) for VGS <= VP
    VGS > 0 is outside this lab's model scope.
    """
    validate_jfet_params(idss_mA, vp_V)

    if vgs_V > 0:
        return TransferPoint(
            vgs_v=vgs_V,
            id_mA=float("nan"),
            status="OUT_OF_MODEL_SCOPE",
            message="VGS > 0 V is outside this lab scope; do not apply Shockley equation.",
        )

    if vgs_V <= vp_V:
        return TransferPoint(
            vgs_v=vgs_V,
            id_mA=0.0,
            status="CUTOFF",
            message="VGS <= VP: JFET is at/below cutoff, ID approximated as 0 mA.",
        )

    # Valid Shockley region: VP < VGS <= 0
    id_mA = idss_mA * (1 - (vgs_V / vp_V)) ** 2
    return TransferPoint(
        vgs_v=vgs_V,
        id_mA=id_mA,
        status="OK",
        message="Shockley equation applied in valid region (VP <= VGS <= 0).",
    )


def generate_transfer_curve(
    idss_mA: float,
    vp_V: float,
    vgs_start_V: float | None = None,
    vgs_stop_V: float = 0.0,
    step_V: float = 0.1,
) -> list[TransferPoint]:
    """Generate transfer-curve points using a loop.

    Default range is VP .. 0 V. step_V is applied as a positive magnitude.
    """
    validate_jfet_params(idss_mA, vp_V)
    if step_V <= 0:
        raise ValueError(f"step_V must be > 0, got {step_V}")
    if vgs_stop_V > 0:
        raise ValueError(f"vgs_stop_V must be <= 0 for this lab scope, got {vgs_stop_V}")

    start = vp_V if vgs_start_V is None else vgs_start_V
    if start < vp_V:
        # Allow starting below VP for visualization but points will be cutoff.
        pass
    if start > vgs_stop_V:
        raise ValueError("vgs_start_V must be <= vgs_stop_V")

    points: list[TransferPoint] = []
    vgs = start
    # Loop with epsilon to include endpoint despite floating-point steps.
    epsilon = step_V / 10
    while vgs <= vgs_stop_V + epsilon:
        v = round(vgs, 10)
        # Clamp tiny float overshoot
        if v > vgs_stop_V:
            v = vgs_stop_V
        points.append(shockley_id(idss_mA, vp_V, v))
        vgs += step_V
    # Ensure endpoint exists
    if not points or abs(points[-1].vgs_v - vgs_stop_V) > 1e-9:
        points.append(shockley_id(idss_mA, vp_V, vgs_stop_V))
    return points
