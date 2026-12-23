#!/usr/bin/env python3
"""Verify J1 active fingers and the x8-only mechanical dummy tongue in PCIe_to_M2.epcb2.

Checks:
  1. J1 has 64 pads (A1..A32, B1..B32) with no pads in the x8 dummy area (X >= 84.15 mm).
  2. 4-layer copper keepout REGIONs cover the J1 dummy area (X in [84.15, 99.30], KiCad Y in [30.60, 37.90])
     and inner bevel keepout REGIONs cover In1.Cu/In2.Cu (X in [47.90, 99.35], KiCad Y in [36.40, 38.10]).
  3. No copper LINE, VIA, or PAD overlaps the J1 dummy area on any copper layer.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eprj3_parser import (
    LAYER_BOTTOM,
    LAYER_IN1,
    LAYER_IN2,
    LAYER_TOP,
    MIL_TO_MM,
    arc_bbox_mm,
    get_main_doc,
    path_points_mm,
    pcb_components,
    parse_log_documents,
)

PCB_PATH = Path(__file__).resolve().parents[1] / "PCIe_to_M2_native" / "pcb" / "PCB1.epcb2"
LEGACY_PCB_PATH = Path(__file__).resolve().parents[1] / "unsupport-legacy" / "PCIe_to_M2_readonly_baseline" / "pcb" / "PCIe_to_M2.epcb2"
DUMMY_X_MIN_MM = 84.15
DUMMY_X_MAX_MM = 99.30
DUMMY_Y_MIN_MM = 30.60
DUMMY_Y_MAX_MM = 37.90
BEVEL_X_MIN_MM = 47.90
BEVEL_X_MAX_MM = 99.35
BEVEL_Y_MIN_MM = 36.40
BEVEL_Y_MAX_MM = 38.10
COPPER_LAYERS = {LAYER_TOP, LAYER_BOTTOM, LAYER_IN1, LAYER_IN2}


def _overlaps(ax0: float, ay0: float, ax1: float, ay1: float, bx0: float, by0: float, bx1: float, by1: float) -> bool:
    return not (ax1 <= bx0 or ax0 >= bx1 or ay1 <= by0 or ay0 >= by1)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("board", nargs="?", type=Path, default=None, help="Path to .epcb2 board file (default: native PCB1.epcb2)")
    ap.add_argument("--legacy", action="store_true", help="Audit unmaintained legacy baseline (unsupport-legacy/)")
    ap.add_argument(
        "--allow-x8-dummy-x4-elec",
        action="store_true",
        help="Explicitly authorize the x8-mechanical / x4-electrical 64-pad dummy-tongue design exception",
    )
    args = ap.parse_args(argv)
    board_path = args.board if args.board is not None else (LEGACY_PCB_PATH if args.legacy else PCB_PATH)
    if not board_path.exists():
        print(f"FAIL: PCB not found: {board_path}")
        return 2

    docs = parse_log_documents(board_path)
    pcb = next(d for d in docs if d.doc_type == "PCB")
    fps = {d.uuid: d for d in docs if d.doc_type == "FOOTPRINT"}
    findings: list[str] = []

    if not args.allow_x8_dummy_x4_elec:
        findings.append(
            "x8-mechanical / x4-electrical dummy-tongue design is not implicitly allowed; "
            "pass --allow-x8-dummy-x4-elec to explicitly authorize and verify this exception"
        )

    comps = pcb_components(pcb)
    if "J1" not in comps:
        findings.append("J1 component is missing")
    else:
        j1_comp = comps["J1"]["comp"]
        j1_fp_uuid = comps["J1"]["attrs"].get("Footprint", "")
        j1_fp = fps.get(j1_fp_uuid)
        if j1_fp is None:
            findings.append(f"J1 footprint {j1_fp_uuid} not found")
        else:
            jx = j1_comp["x"] * MIL_TO_MM
            jy = j1_comp["y"] * MIL_TO_MM
            j_rot = math.radians(float(j1_comp.get("angle") or 0.0))
            c_r, s_r = math.cos(j_rot), math.sin(j_rot)
            pads = [b for _, b in j1_fp.iter_type("PAD")]
            expected = {f"{side}{num}" for side in "AB" for num in range(1, 33)}
            actual = {str(p.get("num", "")) for p in pads}
            if actual != expected or len(pads) != 64:
                findings.append(f"J1 pad set mismatch: count={len(pads)}")
            for p in pads:
                lx, ly = p.get("centerX", 0) * MIL_TO_MM, p.get("centerY", 0) * MIL_TO_MM
                px = jx + lx * c_r - ly * s_r
                py = -(jy + lx * s_r + ly * c_r)
                dp = p.get("defaultPad", {})
                pw = dp.get("width", 0.0) * MIL_TO_MM
                ph = dp.get("height", 0.0) * MIL_TO_MM
                pa = math.radians(float(p.get("padAngle") or 0.0)) + j_rot
                hx = (abs(pw * math.cos(pa)) + abs(ph * math.sin(pa))) / 2.0
                hy = (abs(pw * math.sin(pa)) + abs(ph * math.cos(pa))) / 2.0
                if _overlaps(px - hx, py - hy, px + hx, py + hy, DUMMY_X_MIN_MM, DUMMY_Y_MIN_MM, DUMMY_X_MAX_MM, DUMMY_Y_MAX_MM):
                    findings.append(f"J1 pad {p.get('num')} overlaps x8 dummy area at ({px:.2f}, {py:.2f})")

    # Check 4-layer dummy keepout REGIONs & 2-layer inner bevel keepout REGIONs
    dummy_layers: set[int] = set()
    bevel_layers: set[int] = set()
    for _, b in pcb.iter_type("REGION"):
        if "COPPER" not in (b.get("prohibitType") or []):
            continue
        pts = path_points_mm(b.get("path", []))
        if not pts:
            continue
        xs = [p[0] for p in pts]
        ys = [-p[1] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        lid = b.get("layerId")
        if x0 <= DUMMY_X_MIN_MM + 0.1 and x1 >= DUMMY_X_MAX_MM - 0.1 and y0 <= DUMMY_Y_MIN_MM + 0.1 and y1 >= DUMMY_Y_MAX_MM - 0.1:
            dummy_layers.add(lid)
        if x0 <= BEVEL_X_MIN_MM + 0.1 and x1 >= BEVEL_X_MAX_MM - 0.1 and y0 <= BEVEL_Y_MIN_MM + 0.1 and y1 >= BEVEL_Y_MAX_MM - 0.1:
            bevel_layers.add(lid)

    if dummy_layers != COPPER_LAYERS:
        findings.append(f"J1 dummy keepout missing copper layers: got {sorted(dummy_layers)}, expected {sorted(COPPER_LAYERS)}")
    if not {LAYER_IN1, LAYER_IN2}.issubset(bevel_layers):
        findings.append(f"J1 bevel inner keepout missing In1/In2: got {sorted(bevel_layers)}")

    # Check no copper LINE, ARC, VIA, FILL, POLY, or POURED in J1 dummy area
    for _, b in pcb.iter_type("LINE"):
        if b.get("layerId") not in COPPER_LAYERS:
            continue
        x0 = min(b["startX"], b["endX"]) * MIL_TO_MM
        x1 = max(b["startX"], b["endX"]) * MIL_TO_MM
        y0 = min(-b["startY"], -b["endY"]) * MIL_TO_MM
        y1 = max(-b["startY"], -b["endY"]) * MIL_TO_MM
        if _overlaps(x0, y0, x1, y1, DUMMY_X_MIN_MM, DUMMY_Y_MIN_MM, DUMMY_X_MAX_MM, DUMMY_Y_MAX_MM):
            findings.append(f"Copper LINE in J1 dummy area on layer {b.get('layerId')}")

    for _, b in pcb.iter_type("ARC"):
        if b.get("layerId") not in COPPER_LAYERS:
            continue
        ax0, ay0_eda, ax1, ay1_eda = arc_bbox_mm(b)
        if _overlaps(ax0, -ay1_eda, ax1, -ay0_eda, DUMMY_X_MIN_MM, DUMMY_Y_MIN_MM, DUMMY_X_MAX_MM, DUMMY_Y_MAX_MM):
            findings.append(f"Copper ARC in J1 dummy area on layer {b.get('layerId')}")

    for rtype in ("FILL", "POLY"):
        for _, b in pcb.iter_type(rtype):
            if b.get("layerId") not in COPPER_LAYERS:
                continue
            pts = path_points_mm(b.get("path", []))
            if not pts:
                continue
            xs, ys = [p[0] for p in pts], [-p[1] for p in pts]
            if _overlaps(min(xs), min(ys), max(xs), max(ys), DUMMY_X_MIN_MM, DUMMY_Y_MIN_MM, DUMMY_X_MAX_MM, DUMMY_Y_MAX_MM):
                findings.append(f"Copper {rtype} in J1 dummy area on layer {b.get('layerId')}")

    def _pip(px: float, py: float, poly: list[tuple[float, float]]) -> bool:
        inside = False
        n = len(poly)
        for i in range(n):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % n]
            if ((y1 > py) != (y2 > py)) and (px < (x2 - x1) * (py - y1) / (y2 - y1 + 1e-18) + x1):
                inside = not inside
        return inside

    # @invariant: EasyEDA Pro POURED.pourFill uses 10-mil internal units (10 * MIL_TO_MM = 0.254 mm)
    # and encodes [outer_poly, hole1, ...]; test outer minus holes against the J1 dummy box.
    pour_layers = {pid: b.get("layerId") for pid, b in pcb.iter_type("POUR")}
    for rid, b in pcb.iter_type("POURED"):
        try:
            pid = json.loads(rid)[1]
        except Exception:
            pid = ""
        lid = pour_layers.get(pid)
        if lid not in COPPER_LAYERS:
            continue
        for fill in b.get("pourFill", []):
            paths = fill.get("path", [])
            if not paths:
                continue
            outer = [(x * 10.0, -y * 10.0) for x, y in path_points_mm(paths[0])]
            if not outer:
                continue
            ox, oy = [p[0] for p in outer], [p[1] for p in outer]
            if not _overlaps(min(ox), min(oy), max(ox), max(oy), DUMMY_X_MIN_MM, DUMMY_Y_MIN_MM, DUMMY_X_MAX_MM, DUMMY_Y_MAX_MM):
                continue
            holes = [[(x * 10.0, -y * 10.0) for x, y in path_points_mm(h)] for h in paths[1:]]
            in_dummy = any(
                DUMMY_X_MIN_MM <= px <= DUMMY_X_MAX_MM and DUMMY_Y_MIN_MM <= py <= DUMMY_Y_MAX_MM
                for px, py in outer
            ) or any(
                _pip(gx, gy, outer) and not any(_pip(gx, gy, h) for h in holes)
                for gx in (84.2, 88.0, 92.0, 96.0, 99.2)
                for gy in (30.7, 34.0, 37.8)
            )
            if in_dummy:
                findings.append(f"Poured copper ({pid}) in J1 dummy area on layer {lid}")

    for _, b in pcb.iter_type("VIA"):
        vx = float(b["centerX"]) * MIL_TO_MM
        vy = -float(b["centerY"]) * MIL_TO_MM
        r = float(b["viaDiameter"]) * MIL_TO_MM / 2.0
        if _overlaps(vx - r, vy - r, vx + r, vy + r, DUMMY_X_MIN_MM, DUMMY_Y_MIN_MM, DUMMY_X_MAX_MM, DUMMY_Y_MAX_MM):
            findings.append(f"VIA in J1 dummy area at ({vx:.2f}, {vy:.2f})")

    if findings:
        print("audit_j1_dummy_no_copper: FAIL")
        for f in findings:
            print("  -", f)
        return 1

    print("Active design exceptions: [--allow-x8-dummy-x4-elec]")
    print("audit_j1_dummy_no_copper: PASS (64 active x4 pads, 4-layer dummy keepout, 0 copper in dummy area)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
