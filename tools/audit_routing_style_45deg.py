#!/usr/bin/env python3
"""Audit 45-degree parallel-bus routing discipline and non-HS teardrops in .epcb2."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eprj3_parser import LAYER_BOTTOM, LAYER_IN1, LAYER_IN2, LAYER_TOP, MIL_TO_MM, get_main_doc

BOARD = Path("PCIe_to_M2_native/pcb/PCB1.epcb2")
LEGACY_BOARD = Path("unsupport-legacy/PCIe_to_M2_readonly_baseline/pcb/PCIe_to_M2.epcb2")
COPPER_LAYERS = {LAYER_TOP, LAYER_BOTTOM, LAYER_IN1, LAYER_IN2}
TARGET_NETS = {
    "REFCLK_P", "REFCLK_N",
    "PET0_P", "PET0_N", "PET1_P", "PET1_N", "PET2_P", "PET2_N", "PET3_P", "PET3_N",
    "PER0_P", "PER0_N", "PER1_P", "PER1_N", "PER2_P", "PER2_N", "PER3_P", "PER3_N",
    "PERST#", "PEWAKE#", "PRSNT#",
}
ANGLE_TOL_DEG = 0.1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("board", nargs="?", default=None, help="Path to .epcb2 file (default: native PCB1.epcb2)")
    parser.add_argument("--legacy", action="store_true", help="Audit unmaintained legacy baseline (unsupport-legacy/)")
    parser.add_argument(
        "--allow-no-teardrops",
        action="store_true",
        help="Explicitly authorize 0 TEARDROP primitives on native boards without teardrops",
    )
    args = parser.parse_args(argv)

    board_arg = args.board if args.board is not None else str(LEGACY_BOARD if args.legacy else BOARD)
    board_path = Path(board_arg).resolve()
    pcb = get_main_doc(board_path, "PCB")

    checked = 0
    non45: list[str] = []
    for rid, b in pcb.iter_type("LINE"):
        net = b.get("netName", "")
        layer = b.get("layerId")
        if net not in TARGET_NETS or layer not in COPPER_LAYERS:
            continue
        dx = (float(b["endX"]) - float(b["startX"])) * MIL_TO_MM
        dy = (-float(b["endY"]) + float(b["startY"])) * MIL_TO_MM
        if math.hypot(dx, dy) < 1e-4:
            continue
        checked += 1
        ang = math.degrees(math.atan2(dy, dx)) % 180.0
        nearest = round(ang / 45.0) * 45.0
        if abs(ang - nearest) > ANGLE_TOL_DEG:
            non45.append(
                f"{rid} ({net} L{layer}): ang={ang:.2f} deg "
                f"({float(b['startX'])*MIL_TO_MM:.3f},{-float(b['startY'])*MIL_TO_MM:.3f})->"
                f"({float(b['endX'])*MIL_TO_MM:.3f},{-float(b['endY'])*MIL_TO_MM:.3f})"
            )

    teardrops = list(pcb.iter_type("TEARDROP"))
    empty_td = [rid for rid, b in teardrops if not b or not b.get("path")]

    print("# 45-Degree Bus Routing & Teardrop Audit\n")
    print(f"Board: `{board_arg}`\n")
    findings: list[str] = []
    if checked == 0:
        findings.append("No target-net copper LINE segments found")
    if non45:
        findings.append(f"{len(non45)} non-0/45/90 deg segments found (first: {non45[0]})")
    if len(teardrops) == 0 and not args.allow_no_teardrops:
        findings.append(
            "No TEARDROP primitives found (pass --allow-no-teardrops to explicitly authorize 0 teardrops)"
        )
    if empty_td:
        findings.append(f"{len(empty_td)} empty/malformed TEARDROP records: {empty_td}")

    if findings:
        print(f"Result: **FAIL** ({len(findings)} findings)")
        for f in findings:
            print(f"- {f}")
        return 1

    active = ["--allow-no-teardrops"] if (len(teardrops) == 0 and args.allow_no_teardrops) else []
    print(f"Active design exceptions: {active or 'none'}")
    print(
        f"Result: **PASS** ({checked} target-net segments checked, 0 non-45 deg segments; "
        f"{len(teardrops)} valid TEARDROP primitives)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
