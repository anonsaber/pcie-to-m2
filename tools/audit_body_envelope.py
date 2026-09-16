#!/usr/bin/env python3
"""Audit 16 -- SMD body-envelope pairwise clearance.

WHY THIS EXISTS
---------------
KiCad DRC `courtyards_overlap` reports 0 when two F.CrtYd rectangles meet, even
if the real component bodies already interpenetrate.  That is exactly how the
6th external audit's blocking finding (L1 inductor vs CSS1 cap, bodies
overlapping 0.25 mm in Y) slipped through: both courtyards were shorter in Y
than the manufacturer maximum body, so the DRC saw a clean 0 mm and the bodies
were already colliding.

This gate therefore does NOT read courtyards at all.  It estimates each SMD
component's maximum body envelope from geometry that is independent of the
courtyard, and reports the body-to-body clearance between every pair.

ENVELOPE SOURCE PRIORITY
------------------------
1. BODY_MAX_MM overrides below -- manufacturer maximum body, applied wherever
   the repo holds datasheet evidence for that reference.  Strongest source,
   takes precedence over any file graphics because F.Fab has been observed to
   understate the real case (L1: F.Fab 6.6 in Y vs case 6.8; CSS1: F.Fab 1.6
   in X vs case 1.7).
2. Board-embedded F.Fab graphics of the footprint instance (the body outline
   KiCad actually plots).  Read from PCIe_to_M2.kicad_pcb, never assumed from
   the library file, so a library/board divergence cannot hide from this gate
   the way it hid from DRC.
3. Library F.Fab, if the board instance carries no F.Fab graphics.
4. F.CrtYd, clearly labelled "courtyard proxy".  Courtyard is NOT body
   evidence -- it is only a conservative stand-in (courtyard normally encloses
   the body, so this source can only over-state the body, never under-state
   it, unless the courtyard itself is undersized; parts judged on this source
   are listed by name in the report).
5. Neither: the part is reported as UNVERIFIABLE and excluded from pairing.

Pad geometry is deliberately NOT used as a body estimate.  A pad union is copper,
not a component body: pads of a 0603 part span 2.6 mm while its body is 1.60 mm.
Treating pads as the body produced a false "overlap" between RACT1 and DACT1,
whose pads genuinely overlap by 0.1 mm -- but both pads sit on net /ACT_LED_A,
so the overlap is the intended electrical connection, not a body collision.

LEVELS
------
* overlap   clearance < 0      bodies interpenetrate -> exit 1
* tight     0 <= clearance < --min-gap (default 0.30 mm)
                              -> reported, exit 0 (review item, not a block)

"tight" is informational on purpose.  A sub-0.30 mm body gap is a review item
for the layout owner; it is not the class of defect that blocked the 6th audit,
which was a genuine overlap.  Promoting it to a hard block would add a defect
class this gate was never scoped to clear.

Usage:  python tools/audit_body_envelope.py [--min-gap 0.30] [--list-all]
"""

from __future__ import annotations

import argparse
import math
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PCB = ROOT / "PCIe_to_M2.kicad_pcb"
LIB_DIRS = [ROOT / "libraries" / "Production.pretty", ROOT / "libraries" / "Custom.pretty"]

# Manufacturer maximum body, mm, keyed by reference.  Only the parts for which
# the repo holds datasheet evidence proving F.Fab understates the max body are
# listed here; every other reference is judged on its declared F.Fab.  L and W
# are the two in-plane axes in the footprint's unrotated frame.
BODY_MAX_MM = {
    # CENKER CKST0603 datasheet, max case 6.0 x 6.8.  Board F.Fab is 7.4 x 6.6:
    # 0.75 too long in X, 0.20 too short in Y -- so the Y-direction courtyard
    # shortfall that hid the collision.
    "L1": (6.0, 6.8),
    # CCTC TCC0603X7R104K500CT acknowledgement drawing DRAAW108N-0 section 5,
    # 0603 = 1608 metric, L 1.60 +/-0.10, W 0.80 +/-0.10, thickness code C
    # -> maximum 1.70 x 0.90.  Board F.Fab is 1.60 x 0.90, 0.10 short in X.
    "CSS1": (1.70, 0.90),
}

NO_BODY_EVIDENCE = "no-datasheet-evidence"


def footprint_blocks(text: str) -> list[tuple[int, str]]:
    """Return [(start_line_no, block_text)] for every (footprint ...) section."""
    lines = text.split("\n")
    out: list[tuple[int, str]] = []
    i = 0
    while i < len(lines):
        if lines[i].lstrip().startswith("(footprint") and "(layer" not in lines[i]:
            depth = 0
            for j in range(i, len(lines)):
                line = lines[j]
                depth += line.count("(") - line.count(")")
                if depth <= 0:
                    out.append((i + 1, "\n".join(lines[i : j + 1])))
                    i = j + 1
                    break
            else:
                break
        else:
            i += 1
    return out


def balanced_shapes(block: str, layer: str) -> list[str]:
    """Shape sections carrying the given layer, located by balanced-paren scan."""
    out: list[str] = []
    for match in re.finditer(r"\(fp_(line|rect|poly|circle)\b", block):
        start, depth, j = match.start(), 0, match.start()
        while j < len(block):
            if block[j] == "(":
                depth += 1
            elif block[j] == ")":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        section = block[start : j + 1]
        if f'(layer "{layer}")' in section:
            out.append(section)
    return out


def shape_bbox(section: str) -> tuple[float, float, float, float]:
    kind = re.match(r"\(fp_(line|rect|poly|circle)", section).group(1)
    if kind == "poly":
        pts = re.findall(r"\(xy\s+([-\d.]+)\s+([-\d.]+)\)", section)
        xs = [float(a) for a, _ in pts]
        ys = [float(b) for _, b in pts]
        return min(xs), min(ys), max(xs), max(ys)
    if kind == "circle":
        centre = re.search(r"\(center\s+([-\d.]+)\s+([-\d.]+)\)", section)
        end = re.search(r"\(end\s+([-\d.]+)\s+([-\d.]+)\)", section)
        if not centre or not end:
            raise ValueError("fp_circle without center/end")
        cx, cy = float(centre.group(1)), float(centre.group(2))
        # KiCad fp_circle stores the radius as the distance center -> end.
        r = math.dist((cx, cy), (float(end.group(1)), float(end.group(2))))
        return cx - r, cy - r, cx + r, cy + r
    starts = re.findall(r"\(start\s+([-\d.]+)\s+([-\d.]+)\)", section)
    ends = re.findall(r"\(end\s+([-\d.]+)\s+([-\d.]+)\)", section)
    pairs = []
    for (sx, sy), (ex, ey) in zip(starts, ends):
        pairs.append((float(sx), float(sy), float(ex), float(ey)))
    if not pairs:
        raise ValueError("fp_line/fp_rect without start/end")
    xs = [float(v) for p in pairs for v in (p[0], p[2])]
    ys = [float(v) for p in pairs for v in (p[1], p[3])]
    return min(xs), min(ys), max(xs), max(ys)


def layer_bbox(block: str, layer: str) -> tuple[float, float, float, float] | None:
    boxes = [shape_bbox(s) for s in balanced_shapes(block, layer)]
    if not boxes:
        return None
    return min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)


def pad_union_bbox(block: str) -> tuple[float, float, float, float] | None:
    boxes: list[tuple[float, float, float, float]] = []
    for match in re.finditer(r"\(pad\b.*?\(at\s+([-\d.]+)\s+([-\d.]+)\)", block, re.S):
        pad_start = match.start()
        size = re.search(r"\(size\s+([-\d.]+)\s+([-\d.]+)\)", block[pad_start : pad_start + 400])
        if not size:
            continue
        x, y = float(match.group(1)), float(match.group(2))
        w, h = float(size.group(1)), float(size.group(2))
        boxes.append((x - w / 2, y - h / 2, x + w / 2, y + h / 2))
    if not boxes:
        return None
    return min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)


def lib_body_bbox(lib_id: str | None) -> tuple[tuple[float, float, float, float], str] | None:
    if not lib_id:
        return None
    name = lib_id.split(":", 1)[1]
    for directory in LIB_DIRS:
        path = directory / f"{name}.kicad_mod"
        if path.exists():
            text = path.read_text(encoding="utf-8")
            box = layer_bbox(text, "F.Fab")
            if box is not None:
                return box, f"library F.Fab ({name})"
            box = layer_bbox(text, "F.CrtYd")
            if box is not None:
                return box, f"library courtyard proxy ({name})"
    return None


def rotate_translate(box: tuple[float, float, float, float], rot_deg: float, x: float, y: float) -> tuple[float, float, float, float]:
    x0, y0, x1, y1 = box
    angle = math.radians(rot_deg)
    cos_a, sin_a = math.cos(angle), math.sin(angle)
    corners = [(cx * cos_a - cy * sin_a + x, cx * sin_a + cy * cos_a + y) for cx, cy in ((x0, y0), (x0, y1), (x1, y0), (x1, y1))]
    return min(c[0] for c in corners), min(c[1] for c in corners), max(c[0] for c in corners), max(c[1] for c in corners)


def clearance(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> tuple[float, float, float]:
    """Return (clearance, dx, dy).  Negative clearance means the bodies overlap."""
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
    parser.add_argument("--min-gap", type=float, default=0.30, help="informational tight-clearance threshold, mm")
    parser.add_argument("--list-all", action="store_true", help="print every pair, not just the tight ones")
    args = parser.parse_args()

    if not PCB.exists():
        print(f"audit_body_envelope: board not found: {PCB}", file=sys.stderr)
        return 2

    envelopes: dict[str, tuple[tuple[float, float, float, float], str]] = {}
    unverifiable: list[str] = []
    for line_no, block in footprint_blocks(PCB.read_text(encoding="utf-8")):
        ref = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', block)
        attr = re.search(r"\(attr\s+(\w+)", block)
        if not ref or not (attr and "smd" in attr.group(1).split()):
            continue
        at = re.search(r"\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+)?)?\s*\)", block)
        if not at:
            continue
        x, y = float(at.group(1)), float(at.group(2))
        rot = float(at.group(3) or 0.0)
        lib_id = re.search(r'\(footprint\s+"([^"]+)"', block)
        ref_name = ref.group(1)

        box = layer_bbox(block, "F.Fab")
        source = f"board F.Fab (line {line_no})"
        if box is None:
            lib = lib_body_bbox(lib_id.group(1) if lib_id else None)
            if lib is None:
                unverifiable.append(ref_name)
                continue
            box, source = lib
        if ref_name in BODY_MAX_MM:
            # Manufacturer max body takes precedence: F.Fab/courtyard can only
            # understate the real case for these references (the very defect
            # the 6th audit caught), so the body is taken as the maximum of
            # the declared graphics and the datasheet case.
            longest, widest = BODY_MAX_MM[ref_name]
            fx0, fy0, fx1, fy1 = box
            fab_half_x = abs(fx1 - fx0) / 2
            fab_half_y = abs(fy1 - fy0) / 2
            half_x = max(longest / 2, fab_half_x)
            half_y = max(widest / 2, fab_half_y)
            box = (-half_x, -half_y, half_x, half_y)
            source = f"manufacturer max body {longest}x{widest} mm (datasheet; file graphics enlarged where shorter)"
        envelopes[ref_name] = (rotate_translate(box, rot, x, y), source)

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

    print(f"audit_body_envelope: SMD footprints={len(envelopes)} verified + {len(unverifiable)} unverifiable  pairs={len(pairs)}")
    print(f"  body overlaps (clearance < 0 mm)      : {len(overlaps)}")
    print(f"  tight clearances (< {args.min_gap:.2f} mm)     : {len(tight)}")
    if unverifiable:
        print(f"  UNVERIFIABLE (no F.Fab in board or library, body unknown): {', '.join(unverifiable)}")

    for clear, first, second, dx, dy in overlaps:
        print(f"  OVERLAP  {first} <-> {second}: clearance {clear:+.4f} mm (dx={dx:+.3f}, dy={dy:+.3f})")
    for clear, first, second, dx, dy in tight:
        print(f"  TIGHT    {first} <-> {second}: clearance {clear:+.4f} mm (dx={dx:+.3f}, dy={dy:+.3f})")

    if args.list_all:
        for clear, first, second, dx, dy in pairs:
            print(f"  {first} {second} clear={clear:+.4f}mm (dx={dx:+.3f},dy={dy:+.3f})")

    print("\nEnvelope sources:")
    for ref_name in refs:
        box, source = envelopes[ref_name]
        print(f"  {ref_name:10s} {source}")
        print(f"               x[{box[0]:8.3f},{box[2]:8.3f}] y[{box[1]:8.3f},{box[3]:8.3f}]")

    if overlaps:
        print("\nRESULT: FAIL -- body envelopes interpenetrate.")
        return 1
    print(f"\nRESULT: PASS -- no body overlap; {len(tight)} tight clearance review item(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
