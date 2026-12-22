"""Lab 06 FET Bias & Q-Point Engine (N-channel DC).

Supports:
- Devices: JFET, d-MOSFET, e-MOSFET
- Bias topologies: fixed, self, divider, feedback (EE01..EE09)
- Units: mA, kOhm, V (and K in mA/V^2 for e-MOSFET)
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class CasePreset:
    code: str
    device: str
    bias: str
    label: str
    params: dict[str, float]
    notes: str


PRESETS: dict[str, CasePreset] = {
    "EE01": CasePreset(
        code="EE01",
        device="jfet",
        bias="fixed",
        label="JFET Fixed Bias",
        params={"vdd": 15.0, "rd": 2.0, "rs": 0.0, "rg": 1000.0, "r1": 0.0, "r2": 0.0, "vg": -1.5, "idss": 8.0, "vp": -4.0},
        notes="N-channel JFET fixed gate bias (VGS <= 0 required by model).",
    ),
    "EE02": CasePreset(
        code="EE02",
        device="jfet",
        bias="self",
        label="JFET Self-Bias",
        params={"vdd": 15.0, "rd": 2.0, "rs": 1.0, "rg": 1000.0, "r1": 0.0, "r2": 0.0, "vg": 0.0, "idss": 8.0, "vp": -4.0},
        notes="Reference EE02: IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V.",
    ),
    "EE03": CasePreset(
        code="EE03",
        device="jfet",
        bias="divider",
        label="JFET Voltage-Divider Bias",
        params={"vdd": 15.0, "rd": 1.0, "rs": 1.0, "rg": 0.0, "r1": 400.0, "r2": 100.0, "vg": 0.0, "idss": 8.0, "vp": -4.0},
        notes="Reference EE03: VG = VDD*R2/(R1+R2) = 3 V, VGS = VG - ID*RS.",
    ),
    "EE04": CasePreset(
        code="EE04",
        device="d_mosfet",
        bias="fixed",
        label="d-MOSFET Fixed Bias",
        params={"vdd": 15.0, "rd": 0.5, "rs": 0.0, "rg": 1000.0, "r1": 0.0, "r2": 0.0, "vg": 1.0, "idss": 8.0, "vp": -4.0},
        notes="Reference EE04: d-MOSFET allows VGS > 0 within model limits.",
    ),
    "EE05": CasePreset(
        code="EE05",
        device="d_mosfet",
        bias="self",
        label="d-MOSFET Self-Bias",
        params={"vdd": 15.0, "rd": 1.0, "rs": 0.5, "rg": 1000.0, "r1": 0.0, "r2": 0.0, "vg": 0.0, "idss": 8.0, "vp": -4.0},
        notes="d-MOSFET self-bias with RS feedback.",
    ),
    "EE06": CasePreset(
        code="EE06",
        device="d_mosfet",
        bias="divider",
        label="d-MOSFET Voltage-Divider Bias",
        params={"vdd": 15.0, "rd": 0.5, "rs": 0.2, "rg": 0.0, "r1": 400.0, "r2": 100.0, "vg": 0.0, "idss": 8.0, "vp": -4.0},
        notes="Reference EE06: d-MOSFET voltage divider + source resistor.",
    ),
    "EE07": CasePreset(
        code="EE07",
        device="e_mosfet",
        bias="fixed",
        label="e-MOSFET Fixed Bias",
        params={"vdd": 15.0, "rd": 2.0, "rs": 0.0, "rg": 1000.0, "r1": 0.0, "r2": 0.0, "vg": 4.0, "vt": 2.0, "k": 1.0},
        notes="Reference EE07: Square-law ID = K*(VGS - VT)^2; VGS <= VT is cutoff.",
    ),
    "EE08": CasePreset(
        code="EE08",
        device="e_mosfet",
        bias="divider",
        label="e-MOSFET Voltage-Divider Bias",
        params={"vdd": 15.0, "rd": 2.0, "rs": 0.5, "rg": 0.0, "r1": 200.0, "r2": 100.0, "vg": 0.0, "vt": 2.0, "k": 0.5},
        notes="Reference EE08: e-MOSFET voltage divider with RS.",
    ),
    "EE09": CasePreset(
        code="EE09",
        device="e_mosfet",
        bias="feedback",
        label="e-MOSFET Drain-to-Gate Feedback",
        params={"vdd": 12.0, "rd": 2.0, "rs": 0.0, "rg": 1000.0, "r1": 0.0, "r2": 0.0, "vg": 0.0, "vt": 2.0, "k": 1.0},
        notes="Reference EE09: VG ~= VD = VDD - ID*RD (source grounded).",
    ),
}


@dataclass
class SolveOutput:
    case_code: str
    device: str
    bias: str
    status: str
    message: str
    equation_summary: str
    idq_mA: float | None
    vgsq_V: float | None
    vdsq_V: float | None
    vg_V: float | None
    vs_V: float | None
    vd_V: float | None
    vds_min_V: float | None
    transfer_curve: list[dict[str, float]] = field(default_factory=list)
    bias_line: list[dict[str, float]] = field(default_factory=list)
    load_line: list[dict[str, float]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _device_id(device: str, vgs: float, params: dict[str, float]) -> float:
    if device in ("jfet", "d_mosfet"):
        idss = params["idss"]
        vp = params["vp"]
        if vgs <= vp:
            return 0.0
        return idss * ((1.0 - vgs / vp) ** 2)
    if device == "e_mosfet":
        vt = params["vt"]
        k = params["k"]
        if vgs <= vt:
            return 0.0
        return k * ((vgs - vt) ** 2)
    raise ValueError(f"Unsupported device: {device}")


def _solve_id_bisection(
    device: str,
    bias: str,
    params: dict[str, float],
    vdd: float,
    rd: float,
    rs: float,
    vg_fixed: float,
) -> float:
    """Solve ID >= 0 where f(ID) = ID - I_device(VGS(ID)) = 0."""
    i_max = max(params.get("idss", 20.0) * 2.5, params.get("k", 2.0) * (vdd ** 2) + 5.0, 25.0)

    def f(i_ma: float) -> float:
        if bias == "fixed":
            vgs = vg_fixed - i_ma * rs
        elif bias == "self":
            vgs = -i_ma * rs
        elif bias == "divider":
            r1 = params.get("r1", 0.0)
            r2 = params.get("r2", 0.0)
            if r1 + r2 <= 0:
                raise ValueError("R1 + R2 must be > 0 for voltage-divider bias.")
            vg = vdd * (r2 / (r1 + r2))
            vgs = vg - i_ma * rs
        elif bias == "feedback":
            # Source grounded approximation: VGS ~= VD = VDD - ID * RD
            vgs = vdd - i_ma * rd
        else:
            raise ValueError(f"Unsupported bias: {bias}")
        return i_ma - _device_id(device, vgs, params)

    samples = 400
    prev_i = 0.0
    prev_f = f(prev_i)
    candidates: list[tuple[float, float]] = []

    for step in range(1, samples + 1):
        cur_i = (i_max * step) / samples
        cur_f = f(cur_i)
        if abs(cur_f) < 1e-12:
            candidates.append((cur_i, cur_i))
        elif prev_f * cur_f < 0:
            lo, hi = prev_i, cur_i
            for _ in range(80):
                mid = 0.5 * (lo + hi)
                if f(mid) * prev_f <= 0:
                    hi = mid
                else:
                    lo = mid
                    prev_f = f(lo)
            candidates.append((lo, hi))
        prev_i, prev_f = cur_i, cur_f

    if not candidates:
        return 0.0

    # Prefer physical root with VDS >= 0 and non-cutoff if available.
    scored: list[tuple[int, float]] = []
    for lo, hi in candidates:
        root = 0.5 * (lo + hi)
        if bias == "fixed":
            vgs = vg_fixed - root * rs
        elif bias == "self":
            vgs = -root * rs
        elif bias == "divider":
            r1 = params.get("r1", 0.0)
            r2 = params.get("r2", 0.0)
            vgs = vdd * (r2 / (r1 + r2)) - root * rs
        else:
            vgs = vdd - root * rd

        vds = vdd - root * (rd + rs)
        score = 0
        if vds >= 0:
            score += 2
        if device == "jfet" and vgs <= 0.05:
            score += 1
        scored.append((score, root))

    scored.sort(key=lambda x: (-x[0], x[1]))
    return scored[0][1]


def solve_fet_qpoint(
    case_code: str,
    device: str,
    bias: str,
    params: dict[str, float],
) -> SolveOutput:
    warnings: list[str] = []
    vdd = float(params.get("vdd", 15.0))
    rd = float(params.get("rd", 0.0))
    rs = float(params.get("rs", 0.0))
    vg_in = float(params.get("vg", 0.0))

    if vdd <= 0 or rd < 0 or rs < 0:
        raise ValueError("VDD must be > 0 V; RD and RS must be >= 0 kOhm.")

    if device in ("jfet", "d_mosfet"):
        idss = float(params.get("idss", 0.0))
        vp = float(params.get("vp", 0.0))
        if idss <= 0 or vp >= 0:
            raise ValueError("For JFET/d-MOSFET, IDSS must be > 0 mA and VP must be < 0 V.")
        eq_summary = "ID = IDSS * (1 - VGS/VP)^2"
        v_min_axis = min(vp - 1.0, -5.0)
        v_max_axis = 4.0 if device == "d_mosfet" else 0.5
    elif device == "e_mosfet":
        vt = float(params.get("vt", 0.0))
        k_val = float(params.get("k", 0.0))
        if k_val <= 0:
            raise ValueError("For e-MOSFET, K must be > 0 mA/V^2.")
        eq_summary = "ID = K * (VGS - VT)^2"
        v_min_axis = min(-1.0, vt - 2.0)
        v_max_axis = max(vdd, vt + 4.0, 6.0)
    else:
        raise ValueError(f"Unknown device family: {device}")

    idq = _solve_id_bisection(device, bias, params, vdd, rd, rs, vg_in)

    if bias == "fixed":
        vg = vg_in
        vs = idq * rs
        vgs = vg - vs
    elif bias == "self":
        vg = 0.0
        vs = idq * rs
        vgs = -vs
    elif bias == "divider":
        r1 = float(params.get("r1", 0.0))
        r2 = float(params.get("r2", 0.0))
        if r1 + r2 <= 0:
            raise ValueError("R1 + R2 must be > 0 kOhm for voltage-divider bias.")
        vg = vdd * (r2 / (r1 + r2))
        vs = idq * rs
        vgs = vg - vs
    elif bias == "feedback":
        vs = idq * rs
        vd_est = vdd - idq * (rd + rs)
        vg = vd_est
        vgs = vg - vs
    else:
        raise ValueError(f"Unknown bias method: {bias}")

    vd = vdd - idq * rd
    vds = vdd - idq * (rd + rs)

    # Operating region & model checks
    status = "OK_SATURATION"
    if device == "jfet":
        vds_min = vgs - vp
        if vgs > 0.05:
            status = "OUT_OF_MODEL_SCOPE"
            warnings.append("N-channel JFET gate-source forward bias (VGS > 0) is outside ideal model scope.")
        elif vgs <= vp:
            status = "CUTOFF"
            warnings.append("VGS <= VP: JFET is in cutoff (ID ~= 0 mA).")
        elif vds < 0:
            status = "INVALID_OPERATING_POINT"
            warnings.append("VDS < 0 V: infeasible DC bias.")
        elif vds < vds_min:
            status = "MODEL_NOT_APPLICABLE"
            warnings.append(f"Saturation check failed: VDS ({vds:.3f} V) < VGS - VP ({vds_min:.3f} V).")
    elif device == "d_mosfet":
        vds_min = vgs - vp
        if vgs <= vp:
            status = "CUTOFF"
            warnings.append("VGS <= VP: d-MOSFET is in cutoff.")
        elif vds < 0:
            status = "INVALID_OPERATING_POINT"
            warnings.append("VDS < 0 V: infeasible DC bias.")
        elif vds < vds_min:
            status = "MODEL_NOT_APPLICABLE"
            warnings.append(f"Saturation check failed: VDS ({vds:.3f} V) < VGS - VP ({vds_min:.3f} V).")
    else:  # e_mosfet
        vt = float(params["vt"])
        vds_min = max(0.0, vgs - vt)
        if vgs <= vt:
            status = "CUTOFF"
            warnings.append("VGS <= VT: e-MOSFET is in cutoff (ID ~= 0 mA).")
        elif vds < 0:
            status = "INVALID_OPERATING_POINT"
            warnings.append("VDS < 0 V: infeasible DC bias.")
        elif vds < vds_min:
            status = "MODEL_NOT_APPLICABLE"
            warnings.append(f"Saturation check failed: VDS ({vds:.3f} V) < VGS - VT ({vds_min:.3f} V).")

    if bias == "feedback" and rs > 0:
        warnings.append("Drain-to-gate feedback uses source-grounded approximation (VGS ~= VD).")

    # Build Transfer Curve points
    transfer_curve: list[dict[str, float]] = []
    n_pts = 80
    for i in range(n_pts + 1):
        v_val = v_min_axis + (v_max_axis - v_min_axis) * (i / n_pts)
        transfer_curve.append({"vgs": round(v_val, 4), "id": round(_device_id(device, v_val, params), 4)})

    # Build Bias Line points in (VGS, ID)
    bias_line: list[dict[str, float]] = []
    if bias == "fixed":
        bias_line = [{"vgs": round(vg_in, 4), "id": 0.0}, {"vgs": round(vg_in, 4), "id": round(max(idq * 1.5, 10.0), 4)}]
    elif bias in ("self", "divider"):
        vg_line = 0.0 if bias == "self" else vdd * (params["r2"] / (params["r1"] + params["r2"]))
        if rs > 0:
            id_at_min = max(0.0, (vg_line - v_min_axis) / rs)
            id_at_max = max(0.0, (vg_line - v_max_axis) / rs)
            bias_line = [
                {"vgs": round(v_min_axis, 4), "id": round(id_at_min, 4)},
                {"vgs": round(v_max_axis, 4), "id": round(id_at_max, 4)},
            ]
        else:
            bias_line = [{"vgs": round(vg_line, 4), "id": 0.0}, {"vgs": round(vg_line, 4), "id": round(max(idq * 1.5, 10.0), 4)}]
    else:  # feedback
        # Approximate VGS = VDD - ID * RD
        if rd > 0:
            bias_line = [
                {"vgs": round(vdd, 4), "id": 0.0},
                {"vgs": round(max(v_min_axis, vdd - 20.0 * rd), 4), "id": 20.0},
            ]

    # Build DC Drain Load Line: VDS = VDD - ID * (RD + RS)
    r_tot = rd + rs
    i_sat = vdd / r_tot if r_tot > 0 else max(idq * 1.5, 10.0)
    load_line = [
        {"vds": 0.0, "id": round(i_sat, 4)},
        {"vds": round(vdd, 4), "id": 0.0},
    ]

    msg = warnings[0] if warnings else "Physical Q-point verified under lab DC model."

    return SolveOutput(
        case_code=case_code,
        device=device,
        bias=bias,
        status=status,
        message=msg,
        equation_summary=eq_summary,
        idq_mA=round(idq, 5),
        vgsq_V=round(vgs, 5),
        vdsq_V=round(vds, 5),
        vg_V=round(vg, 5),
        vs_V=round(vs, 5),
        vd_V=round(vd, 5),
        vds_min_V=round(vds_min, 5),
        transfer_curve=transfer_curve,
        bias_line=bias_line,
        load_line=load_line,
        warnings=warnings,
    )
