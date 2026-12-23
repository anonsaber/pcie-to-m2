#!/usr/bin/env python3
"""Audit 16 -- SMD body-envelope pairwise clearance (EasyEDA Pro .epcb2).

Estimates each SMD component's maximum body envelope from:
  1. BODY_MAX_MM overrides (datasheet-proven max case for L1 and CSS1).
  2. Footprint Top Assembly (layerId=9, F.Fab equivalent).
  3. Footprint Courtyard (layerId=76, F.CrtYd proxy).

Usage:  python3 tools/audit_body_envelope.py [--min-gap 0.30] [--list-all]
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eprj3_parser import LAYER_TOP_ASSY, MIL_TO_MM, arc_bbox_mm, parse_log_documents, path_points_mm, pcb_components

ROOT = Path(__file__).resolve().parents[1]
PCB = ROOT / "PCIe_to_M2_native" / "pcb" / "PCB1.epcb2"
LEGACY_PCB = ROOT / "unsupport-legacy" / "PCIe_to_M2_readonly_baseline" / "pcb" / "PCIe_to_M2.epcb2"
LAYER_COMPONENT_SHAPE = 48
LAYER_COURTYARD = 76
EXCLUDED_REFS = {"J1", "H3", "H4", "H5", "H6", "H7"}

BODY_MAX_MM = {
    "L1": (6.0, 6.8),
    "CSS1": (1.7, 0.9),
}

# Hard anti-regression clearance floors (mm):
# - Every SMD pair must stay >= DEFAULT_MIN_CLEARANCE_MM unless explicitly waived.
# - U1 <-> CIN1 is waived to >= 0.25 mm per RT8296A_DS8296A-08.pdf p.13
#   ("Put the input capacitor as close as possible to the device pins (VIN and GND)").
# - RPEDET1 <-> J2 and U1 <-> CBOOT1 lock in the manual rework clearance improvements.
DEFAULT_MIN_CLEARANCE_MM = 0.30
PAIR_MIN_CLEARANCE_MM = {
    frozenset(("U1", "CIN1")): 0.25,
    frozenset(("RPEDET1", "J2")): 0.50,
    frozenset(("U1", "CBOOT1")): 0.30,
}


def fp_layer_bbox(fp_doc, layer_id: int) -> tuple[float, float, float, float] | None:
    xs: list[float] = []
    ys: list[float] = []
    for _, b in fp_doc.iter_type("LINE"):
        if b.get("layerId") == layer_id:
            xs.extend([b["startX"] * MIL_TO_MM, b["endX"] * MIL_TO_MM])
            ys.extend([-b["startY"] * MIL_TO_MM, -b["endY"] * MIL_TO_MM])
    for _, b in fp_doc.iter_type("ARC"):
        if b.get("layerId") == layer_id:
            ax0, ay0_eda, ax1, ay1_eda = arc_bbox_mm(b)
            xs.extend([ax0, ax1])
            ys.extend([-ay1_eda, -ay0_eda])
    for _, b in fp_doc.iter_type("POLY"):
        if b.get("layerId") == layer_id:
            for x, y in path_points_mm(b.get("path", [])):
                xs.append(x)
                ys.append(-y)
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def rotate_translate(
    box: tuple[float, float, float, float], rot_deg: float, cx: float, cy: float
) -> tuple[float, float, float, float]:
    x0, y0, x1, y1 = box
    rad = math.radians(rot_deg)
    c, s = math.cos(rad), math.sin(rad)
    corners = []
    for px, py in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        rx = px * c + py * s + cx
        ry = -px * s + py * c + cy
        corners.append((rx, ry))
    return min(p[0] for p in corners), min(p[1] for p in corners), max(p[0] for p in corners), max(p[1] for p in corners)


def clearance(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> tuple[float, float, float]:
    dx = max(b[0] - a[2], a[0] - b[2])
    dy = max(b[1] - a[3], a[1] - b[3])
    if dx < 0 and dy < 0:
        return min(dx, dy), dx, dy
    if dx < 0:
        return dy, dx, dy
    if dy < 0:
        return dx, dx, dy
    return math.hypot(dx, dy), dx, dy


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--board", type=Path, default=None, help="target .epcb2 path (default: native PCB1.epcb2)")
    parser.add_argument("--legacy", action="store_true", help="Audit unmaintained legacy baseline (unsupport-legacy/)")
    parser.add_argument("--min-gap", type=float, default=0.30, help="informational tight-clearance threshold, mm")
    parser.add_argument("--list-all", action="store_true", help="print every pair, not just the tight ones")
    args = parser.parse_args()

    board_path = (args.board if args.board is not None else (LEGACY_PCB if args.legacy else PCB)).resolve()
    if not board_path.exists():
        print(f"audit_body_envelope: board not found: {board_path}", file=sys.stderr)
        return 2

    docs = parse_log_documents(board_path)
    pcb = next(d for d in docs if d.doc_type == "PCB")
    fps = {d.uuid: d for d in docs if d.doc_type == "FOOTPRINT"}
    comps = pcb_components(pcb)

    envelopes: dict[str, tuple[tuple[float, float, float, float], str]] = {}
    unverifiable: list[str] = []

    for ref, info in comps.items():
        if ref in EXCLUDED_REFS:
            continue
        comp = info["comp"]
        fp_uuid = info["attrs"].get("Footprint", "")
        fp_doc = fps.get(fp_uuid)
        if fp_doc is None:
            unverifiable.append(ref)
            continue
        x = comp["x"] * MIL_TO_MM
        y = -comp["y"] * MIL_TO_MM
        rot = float(comp.get("angle") or comp.get("rotation") or 0.0)

        box = fp_layer_bbox(fp_doc, LAYER_TOP_ASSY)
        source = f"Top Assembly ({info['attrs'].get('Origin Footprint', fp_uuid)})"
        if box is None:
            box = fp_layer_bbox(fp_doc, LAYER_COMPONENT_SHAPE)
            source = f"Component Shape L48 ({info['attrs'].get('Origin Footprint', fp_uuid)})"
        if box is None:
            box = fp_layer_bbox(fp_doc, LAYER_COURTYARD)
            source = f"courtyard proxy ({info['attrs'].get('Origin Footprint', fp_uuid)})"
        if box is None and ref not in BODY_MAX_MM:
            unverifiable.append(ref)
            continue

        if ref in BODY_MAX_MM:
            longest, widest = BODY_MAX_MM[ref]
            if box is not None:
                fx0, fy0, fx1, fy1 = box
                half_x = max(longest / 2, abs(fx1 - fx0) / 2)
                half_y = max(widest / 2, abs(fy1 - fy0) / 2)
            else:
                half_x, half_y = longest / 2, widest / 2
            box = (-half_x, -half_y, half_x, half_y)
            source = f"manufacturer max body {longest}x{widest} mm"

        envelopes[ref] = (rotate_translate(box, rot, x, y), source)

    if not envelopes:
        print("audit_body_envelope: no SMD footprints found")
        return 2

    pairs: list[tuple[float, str, str, float, float]] = []
    refs = list(envelopes)
    for i, first in enumerate(refs):
        for second in refs[i + 1 :]:
            clear, dx, dy = clearance(envelopes[first][0], envelopes[second][0])
            pairs.append((clear, first, second, dx, dy))
    pairs.sort(key=lambda p: p[0])

    overlaps = [p for p in pairs if p[0] < 0]
    tight = [p for p in pairs if 0 <= p[0] < args.min_gap]
    seen_pairs = {frozenset((a, b)): clear for clear, a, b, _, _ in pairs}
    missing_guarded = sorted(
        " <-> ".join(sorted(k)) for k in PAIR_MIN_CLEARANCE_MM if k not in seen_pairs
    )
    regressions = [
        (clear, a, b, dx, dy, PAIR_MIN_CLEARANCE_MM.get(frozenset((a, b)), DEFAULT_MIN_CLEARANCE_MM))
        for clear, a, b, dx, dy in pairs
        if 0 <= clear < PAIR_MIN_CLEARANCE_MM.get(frozenset((a, b)), DEFAULT_MIN_CLEARANCE_MM)
    ]

    print(f"audit_body_envelope: SMD footprints={len(envelopes)} verified + {len(unverifiable)} unverifiable  pairs={len(pairs)}")
    print(f"  body overlaps (clearance < 0 mm)      : {len(overlaps)}")
    print(f"  tight clearances (< {args.min_gap:.2f} mm)     : {len(tight)}")
    print(f"  clearance floor regressions           : {len(regressions)}")
    for clear, a, b, dx, dy in overlaps:
        print(f"  OVERLAP  {a} <-> {b}: clearance {clear:+.4f} mm (dx={dx:+.3f}, dy={dy:+.3f})")
    for clear, a, b, dx, dy in tight:
        print(f"  TIGHT    {a} <-> {b}: clearance {clear:+.4f} mm (dx={dx:+.3f}, dy={dy:+.3f})")
    for clear, a, b, dx, dy, floor in regressions:
        print(f"  REGRESS  {a} <-> {b}: clearance {clear:+.4f} mm < floor {floor:.2f} mm (dx={dx:+.3f}, dy={dy:+.3f})")
    for pair_name in missing_guarded:
        print(f"  MISSING  guarded pair not found: {pair_name}")

    if args.list_all:
        for clear, a, b, dx, dy in pairs:
            print(f"  {a:8s} <-> {b:8s} {clear:+.4f} mm (dx={dx:+.3f}, dy={dy:+.3f})")

    if overlaps or unverifiable or regressions or missing_guarded:
        print("RESULT: FAIL")
        return 1
    print(f"RESULT: PASS -- no body overlap or floor regression; {len(tight)} tight clearance review item(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
