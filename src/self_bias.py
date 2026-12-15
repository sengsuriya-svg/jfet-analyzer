"""Self-bias DC operating-point solver for N-channel JFET.

Units convention:
- IDSS, IDQ: mA
- VDD, VP, VGSQ, VDSQ: V
- RD, RS: kOhm

Equations:
- Shockley (valid region): ID = IDSS * (1 - VGS/VP)^2, VP <= VGS <= 0
- Self-bias: VG ~ 0 (IG ~ 0), VS = ID*RS, VGS = -ID*RS
- Load line: VDS = VDD - ID*(RD + RS)
- Saturation check (N-channel): VDS >= VGS - VP
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

from .jfet_model import validate_jfet_params


@dataclass
class SelfBiasResult:
    idq_mA: float | None
    vgsq_V: float | None
    vdsq_V: float | None
    vds_min_V: float | None
    status: str
    message: str
    roots: list[dict]

    def to_dict(self) -> dict:
        return asdict(self)


def _validate_circuit_params(vdd_V: float, rd_kohm: float, rs_kohm: float) -> None:
    if vdd_V <= 0:
        raise ValueError(f"VDD must be > 0 V, got {vdd_V}")
    if rd_kohm < 0:
        raise ValueError(f"RD must be >= 0 kOhm, got {rd_kohm}")
    if rs_kohm <= 0:
        raise ValueError(f"RS must be > 0 kOhm for self-bias, got {rs_kohm}")


def solve_self_bias(
    vdd_V: float,
    rd_kohm: float,
    rs_kohm: float,
    idss_mA: float,
    vp_V: float,
) -> SelfBiasResult:
    """Solve N-channel JFET self-bias Q-point.

    Combines:
      ID = IDSS*(1 - VGS/VP)^2
      VGS = -ID*RS
    => ID = IDSS*(1 + ID*RS/VP)^2  (since VP is negative)

    The quadratic may produce two mathematical roots; only the root with
    VP <= VGS <= 0 and ID >= 0 is physically valid for this model.
    """
    validate_jfet_params(idss_mA, vp_V)
    _validate_circuit_params(vdd_V, rd_kohm, rs_kohm)

    # Quadratic: ID = IDSS * (1 + (RS/VP)*ID)^2
    # Let k = RS/VP (negative because VP < 0)
    # ID = IDSS * (1 + k*ID)^2 = IDSS * (1 + 2k*ID + k^2*ID^2)
    # IDSS*k^2*ID^2 + (2*IDSS*k - 1)*ID + IDSS = 0
    k = rs_kohm / vp_V  # (kOhm/V) numerically gives 1/mA in this unit system
    a = idss_mA * (k**2)
    b = 2 * idss_mA * k - 1
    c = idss_mA

    disc = b**2 - 4 * a * c
    if disc < 0:
        return SelfBiasResult(
            idq_mA=None,
            vgsq_V=None,
            vdsq_V=None,
            vds_min_V=None,
            status="NO_REAL_ROOT",
            message="No real mathematical root found for the Shockley/self-bias equations.",
            roots=[],
        )

    sqrt_disc = math.sqrt(disc)
    raw_roots = [(-b + sqrt_disc) / (2 * a), (-b - sqrt_disc) / (2 * a)]

    roots_info: list[dict] = []
    physical: list[dict] = []
    for idx, id_candidate in enumerate(raw_roots, start=1):
        vgs_candidate = -id_candidate * rs_kohm
        is_physical = (vp_V <= vgs_candidate <= 0) and (id_candidate >= 0)
        info = {
            "root": idx,
            "id_mA": id_candidate,
            "vgs_V": vgs_candidate,
            "physical": is_physical,
            "reason": "within VP <= VGS <= 0" if is_physical else "outside physical JFET range",
        }
        roots_info.append(info)
        if is_physical:
            physical.append(info)

    if len(physical) != 1:
        return SelfBiasResult(
            idq_mA=None,
            vgsq_V=None,
            vdsq_V=None,
            vds_min_V=None,
            status="NO_PHYSICAL_ROOT",
            message=(
                "Could not find exactly one physical root in VP <= VGS <= 0. "
                "Check parameters or model assumptions."
            ),
            roots=roots_info,
        )

    chosen = physical[0]
    idq = float(chosen["id_mA"])
    vgsq = float(chosen["vgs_V"])
    vdsq = vdd_V - idq * (rd_kohm + rs_kohm)
    vds_min = vgsq - vp_V  # saturation boundary for N-channel

    if vdsq < 0:
        return SelfBiasResult(
            idq_mA=idq,
            vgsq_V=vgsq,
            vdsq_V=vdsq,
            vds_min_V=vds_min,
            status="INVALID_OPERATING_POINT",
            message=(
                "Computed VDS is negative; circuit parameters are not physically feasible "
                "for this DC operating point."
            ),
            roots=roots_info,
        )

    if vdsq >= vds_min:
        status = "OK_SATURATION"
        message = (
            "Physical Q-point found. Saturation condition satisfied: "
            f"VDS ({vdsq:.6g} V) >= VGS-VP ({vds_min:.6g} V)."
        )
    else:
        status = "MODEL_NOT_APPLICABLE"
        message = (
            "Mathematical Q-point exists but saturation condition fails: "
            f"VDS ({vdsq:.6g} V) < VGS-VP ({vds_min:.6g} V). "
            "Shockley saturation model is not reliable for this operating point; "
            "do not treat this as a valid Q-point."
        )

    return SelfBiasResult(
        idq_mA=idq,
        vgsq_V=vgsq,
        vdsq_V=vdsq,
        vds_min_V=vds_min,
        status=status,
        message=message,
        roots=roots_info,
    )
