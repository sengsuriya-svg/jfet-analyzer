"""CLI entry point for Lab 05 & Lab 06 FET Bias & Q-Point Analyzer."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.fet_engine import PRESETS, solve_fet_qpoint


def _fmt(value: float | None, digits: int = 6) -> str:
    if value is None:
        return "-"
    return f"{value:.{digits}g}"


def cmd_lab06(args: argparse.Namespace) -> int:
    preset = PRESETS[args.case]
    res = solve_fet_qpoint(preset.code, preset.device, preset.bias, dict(preset.params))
    print(f"\n[{res.case_code}] {preset.label} — {res.status}")
    print(f"IDQ={_fmt(res.idq_mA)} mA, VGSQ={_fmt(res.vgsq_V)} V, VDSQ={_fmt(res.vdsq_V)} V")
    print(f"Nodes: VG={_fmt(res.vg_V)} V, VS={_fmt(res.vs_V)} V, VD={_fmt(res.vd_V)} V, VDS(min)={_fmt(res.vds_min_V)} V")
    print(f"Message: {res.message}")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    from server import run_server
    run_server(args.host, args.port)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="FET Bias & Q-Point Analyzer (Lab 06)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_l6 = sub.add_parser("lab06", help="Run Lab 06 preset EE01..EE09")
    p_l6.add_argument("--case", choices=sorted(PRESETS.keys()), default="EE02")
    p_l6.set_defaults(func=cmd_lab06)

    p_srv = sub.add_parser("serve", help="Start Lab 06 Web UI")
    p_srv.add_argument("--host", default="127.0.0.1")
    p_srv.add_argument("--port", type=int, default=8000)
    p_srv.set_defaults(func=cmd_serve)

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
