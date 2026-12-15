"""CLI entry point for JFET Analyzer (N-channel, DC).

Examples:
  python main.py transfer --idss 8 --vp -4 --out outputs/transfer_curve.png
  python main.py self-bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
  python main.py demo --out outputs/transfer_curve.png
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.jfet_model import generate_transfer_curve, shockley_id
from src.self_bias import solve_self_bias


def _fmt(value: float | None, digits: int = 6) -> str:
    if value is None:
        return "-"
    return f"{value:.{digits}g}"


def print_transfer_table(idss_mA: float, vp_V: float, step_V: float) -> list:
    points = generate_transfer_curve(idss_mA, vp_V, step_V=step_V)
    print(f"\nTransfer Characteristic (N-channel JFET)")
    print(f"Parameters: IDSS={_fmt(idss_mA)} mA, VP={_fmt(vp_V)} V, step={_fmt(step_V)} V")
    print("-" * 62)
    print(f"{'VGS (V)':>10} {'ID (mA)':>12} {'Status':>18}")
    print("-" * 62)
    for p in points:
        id_text = "-" if p.id_mA != p.id_mA else _fmt(p.id_mA)  # NaN check
        print(f"{p.vgs_v:>10.3f} {id_text:>12} {p.status:>18}")
    print("-" * 62)
    return points


def save_transfer_plot(points, idss_mA: float, vp_V: float, out_path: Path) -> Path | None:
    try:
        import matplotlib.pyplot as plt
    except Exception as e:
        print(f"[WARN] matplotlib not available, skipping plot: {e}")
        return None

    valid = [p for p in points if p.status in ("OK", "CUTOFF")]
    vgs = [p.vgs_v for p in valid]
    ids = [p.id_mA for p in valid]

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(vgs, ids, marker="o", linewidth=2, color="#07766e", label="Shockley model (valid/cutoff)")
    ax.axhline(0, color="#888888", linewidth=0.8)
    ax.axvline(vp_V, color="#a65a2c", linestyle="--", linewidth=1, label=f"VP = {vp_V:g} V")
    ax.axvline(0, color="#888888", linestyle=":", linewidth=1)
    ax.set_title("N-channel JFET Transfer Characteristic")
    ax.set_xlabel("VGS (V)")
    ax.set_ylabel("ID (mA)")
    ax.set_xlim(min(vgs) - 0.2, 0.5)
    ax.set_ylim(-0.2, max(ids) * 1.15 if ids else 1)
    ax.grid(True, alpha=0.3)
    ax.legend()
    ax.text(0.02, 0.95, f"IDSS={idss_mA:g} mA, VP={vp_V:g} V", transform=ax.transAxes,
            va="top", fontsize=9, bbox={"boxstyle": "round", "facecolor": "white", "alpha": 0.8})

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    print(f"Plot saved: {out_path}")
    return out_path


def print_self_bias_result(result) -> None:
    print("\nSelf-Bias Q-Point (N-channel JFET)")
    print("-" * 62)
    print(f"IDQ      : {_fmt(result.idq_mA)} mA")
    print(f"VGSQ     : {_fmt(result.vgsq_V)} V")
    print(f"VDSQ     : {_fmt(result.vdsq_V)} V")
    print(f"VDS(min) : {_fmt(result.vds_min_V)} V  (VGS - VP)")
    print(f"Status   : {result.status}")
    print(f"Message  : {result.message}")
    print("Roots (mathematical/physical check):")
    for r in result.roots:
        print(
            f"  root {r['root']}: ID={_fmt(r['id_mA'])} mA, "
            f"VGS={_fmt(r['vgs_V'])} V, physical={r['physical']} ({r['reason']})"
        )
    print("-" * 62)


def cmd_transfer(args: argparse.Namespace) -> int:
    points = print_transfer_table(args.idss, args.vp, args.step)
    if args.out:
        save_transfer_plot(points, args.idss, args.vp, Path(args.out))
    # quick sample checks for common points
    for test_vgs in [0.0, args.vp / 2, args.vp]:
        p = shockley_id(args.idss, args.vp, test_vgs)
        print(f"Check: VGS={_fmt(test_vgs)} V -> ID={_fmt(p.id_mA)} mA ({p.status})")
    return 0


def cmd_self_bias(args: argparse.Namespace) -> int:
    result = solve_self_bias(args.vdd, args.rd, args.rs, args.idss, args.vp)
    print(f"\nInputs: VDD={_fmt(args.vdd)} V, RD={_fmt(args.rd)} kOhm, RS={_fmt(args.rs)} kOhm, "
          f"IDSS={_fmt(args.idss)} mA, VP={_fmt(args.vp)} V")
    print_self_bias_result(result)
    return 0 if result.status == "OK_SATURATION" else 2


def cmd_demo(args: argparse.Namespace) -> int:
    # Step 5 demo
    points = print_transfer_table(idss_mA=8.0, vp_V=-4.0, step_V=0.5)
    if args.out:
        save_transfer_plot(points, 8.0, -4.0, Path(args.out))

    # Step 6 demo (J4)
    print("\n=== Demo J4: Self-Bias (expected valid saturation) ===")
    r4 = solve_self_bias(vdd_V=15, rd_kohm=2, rs_kohm=1, idss_mA=8, vp_V=-4)
    print("Inputs: VDD=15 V, RD=2 kOhm, RS=1 kOhm, IDSS=8 mA, VP=-4 V")
    print_self_bias_result(r4)

    # Step 6 demo (J5)
    print("\n=== Demo J5: VDD reduced to 6 V (expected warning) ===")
    r5 = solve_self_bias(vdd_V=6, rd_kohm=2, rs_kohm=1, idss_mA=8, vp_V=-4)
    print("Inputs: VDD=6 V, RD=2 kOhm, RS=1 kOhm, IDSS=8 mA, VP=-4 V")
    print_self_bias_result(r5)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="JFET Analyzer (N-channel, DC)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_t = sub.add_parser("transfer", help="Generate transfer characteristic table/plot")
    p_t.add_argument("--idss", type=float, required=True, help="IDSS in mA")
    p_t.add_argument("--vp", type=float, required=True, help="VP (VGS(off)) in V, negative for N-channel")
    p_t.add_argument("--step", type=float, default=0.5, help="VGS step in V (default: 0.5)")
    p_t.add_argument("--out", type=str, default="outputs/transfer_curve.png", help="Output plot path")
    p_t.set_defaults(func=cmd_transfer)

    p_b = sub.add_parser("self-bias", help="Calculate self-bias Q-point")
    p_b.add_argument("--vdd", type=float, required=True, help="VDD in V")
    p_b.add_argument("--rd", type=float, required=True, help="RD in kOhm")
    p_b.add_argument("--rs", type=float, required=True, help="RS in kOhm")
    p_b.add_argument("--idss", type=float, required=True, help="IDSS in mA")
    p_b.add_argument("--vp", type=float, required=True, help="VP (VGS(off)) in V, negative")
    p_b.set_defaults(func=cmd_self_bias)

    p_d = sub.add_parser("demo", help="Run lab demo (J1/J3/J4/J5 values)")
    p_d.add_argument("--out", type=str, default="outputs/transfer_curve.png", help="Output plot path")
    p_d.set_defaults(func=cmd_demo)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ValueError as e:
        print(f"INPUT ERROR: {e}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
