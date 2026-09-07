#!/usr/bin/env python3
"""Cross-check KiCad Edge.Cuts and selected mechanical holes against ASCII DXF."""

from collections import Counter
from pathlib import Path
import argparse, math, os, sys

ROOT = Path("/Applications/KiCad/KiCad.app/Contents")
PYTHON = ROOT / "Frameworks/Python.framework/Versions/3.9/bin/python3.9"
SITE = ROOT / "Frameworks/Python.framework/Versions/3.9/lib/python3.9/site-packages"
if os.environ.get("PCIE_M2_KICAD_PYTHON") != "1":
    if not PYTHON.exists():
        raise SystemExit(f"KiCad Python not found: {PYTHON}")
    os.execve(str(PYTHON), [str(PYTHON), *sys.argv], dict(os.environ, PCIE_M2_KICAD_PYTHON="1"))
sys.path.insert(0, str(SITE))
import pcbnew  # noqa: E402

TOL = 0.002
BOUNDS = (0.0, 0.0, 99.3, 38.0)
HOLE_CONTRACT = {
    ("NPTH", 26.85, 4.0, 0.8), ("NPTH", 26.85, 24.0, 0.55),
    ("PTH", 84.0, 13.0, 3.2), ("NPTH", 92.0, 7.0, 3.4),
    ("NPTH", 92.0, 19.0, 3.4),
}


def xy(point): return pcbnew.ToMM(point.x), pcbnew.ToMM(point.y)
def dist(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])
def ordered(a, b): return tuple(sorted((a, b)))


def parse_dxf(path):
    raw = path.read_text(errors="strict").splitlines()
    if len(raw) % 2: raise RuntimeError("DXF contains an incomplete group-code pair")
    pairs = [(a.strip(), b.strip()) for a, b in zip(raw[0::2], raw[1::2])]
    entities, current, active = [], None, False
    for code, value in pairs:
        if code == "2" and value == "ENTITIES": active = True; continue
        if not active: continue
        if code == "0":
            if current is not None: entities.append(current)
            if value == "ENDSEC": break
            current = {"type": value, "data": {}}
        elif current is not None: current["data"].setdefault(code, []).append(value)
    outline, holes = [], []
    for entity in entities:
        kind, data = entity["type"], entity["data"]
        layer = data.get("8", [""])[0]
        if kind == "LINE" and layer == "OUTLINE":
            if data.get("100") != ["AcDbEntity", "AcDbLine"]:
                raise RuntimeError(f"Malformed DXF LINE subclasses: {data.get('100')}")
            outline.append(("LINE", *ordered((float(data["10"][0]), -float(data["20"][0])), (float(data["11"][0]), -float(data["21"][0])))))
        elif kind == "ARC" and layer == "OUTLINE":
            if data.get("100") != ["AcDbEntity", "AcDbCircle", "AcDbArc"]:
                raise RuntimeError(f"Malformed DXF ARC subclasses: {data.get('100')}")
            center, radius = (float(data["10"][0]), -float(data["20"][0])), float(data["40"][0])
            start_angle, end_angle = map(float, (data["50"][0], data["51"][0]))
            sweep = (end_angle - start_angle) % 360.0
            point_at = lambda angle: (
                center[0] + radius * math.cos(math.radians(angle)),
                center[1] - radius * math.sin(math.radians(angle)),
            )
            ends = [point_at(start_angle), point_at(end_angle)]
            midpoint = point_at(start_angle + sweep / 2.0)
            outline.append(("ARC", center, radius, midpoint, *ordered(*ends)))
        elif kind == "CIRCLE" and layer in {"PTH", "NPTH"}:
            if data.get("100") != ["AcDbEntity", "AcDbCircle"]:
                raise RuntimeError(f"Malformed DXF CIRCLE subclasses: {data.get('100')}")
            holes.append((layer, (float(data["10"][0]), -float(data["20"][0])), 2 * float(data["40"][0])))
        else: raise RuntimeError(f"Unexpected DXF entity/layer: {kind}/{layer}")
    return outline, holes


def read_board(path):
    board = pcbnew.LoadBoard(str(path.resolve()))
    outline = []
    for item in board.GetDrawings():
        if item.GetLayer() != pcbnew.Edge_Cuts: continue
        if item.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            outline.append(("LINE", *ordered(xy(item.GetStart()), xy(item.GetEnd()))))
        elif item.GetShape() == pcbnew.SHAPE_T_ARC:
            outline.append((
                "ARC", xy(item.GetCenter()), pcbnew.ToMM(item.GetRadius()),
                xy(item.GetArcMid()), *ordered(xy(item.GetStart()), xy(item.GetEnd())),
            ))
        else: raise RuntimeError(f"Unsupported Edge.Cuts shape: {item.GetShapeStr()}")
    holes = []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        for pad in fp.Pads():
            drill = pad.GetDrillSize()
            if drill.x <= 0 or drill.y <= 0: continue
            if not (ref in {"H3", "H4", "H5"} or (ref == "J2" and pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH)): continue
            if drill.x != drill.y: raise RuntimeError(f"Round hole required for DXF: {ref}")
            kind = "NPTH" if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH else "PTH"
            holes.append((kind, xy(pad.GetPosition()), pcbnew.ToMM(drill.x)))
    return outline, holes


def same_shape(a, b):
    if a[0] != b[0]: return False
    if a[0] == "LINE": return dist(a[1], b[1]) <= TOL and dist(a[2], b[2]) <= TOL
    return (
        dist(a[1], b[1]) <= TOL
        and abs(a[2] - b[2]) <= TOL
        and dist(a[3], b[3]) <= TOL
        and dist(a[4], b[4]) <= TOL
        and dist(a[5], b[5]) <= TOL
    )


def same_hole(a, b): return a[0] == b[0] and dist(a[1], b[1]) <= TOL and abs(a[2] - b[2]) <= TOL


def match(source, target, comparator, label):
    remaining = list(target)
    for item in source:
        index = next((i for i, candidate in enumerate(remaining) if comparator(item, candidate)), None)
        if index is None: raise RuntimeError(f"No matching {label}: {item}")
        remaining.pop(index)
    if remaining: raise RuntimeError(f"Extra {label}: {remaining}")


def check_closed(outline):
    points = [p for item in outline for p in item[-2:]]
    while points:
        p = points.pop(); indices = [i for i, q in enumerate(points) if dist(p, q) <= TOL]
        if len(indices) != 1: raise RuntimeError(f"Outline endpoint mate count is {len(indices)}: {p}")
        points.pop(indices[0])

    # Degree-two endpoints can still form multiple independent closed loops.
    # This project has one external outline; drill holes are separate CIRCLE
    # entities and must not create additional OUTLINE components.
    remaining = set(range(len(outline)))
    components = 0
    while remaining:
        components += 1
        stack = [remaining.pop()]
        while stack:
            current = stack.pop()
            endpoints = outline[current][-2:]
            neighbours = {
                candidate
                for candidate in remaining
                if any(
                    dist(a, b) <= TOL
                    for a in endpoints
                    for b in outline[candidate][-2:]
                )
            }
            remaining.difference_update(neighbours)
            stack.extend(neighbours)
    if components != 1:
        raise RuntimeError(f"OUTLINE contains {components} independent closed loops; expected 1")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pcb", nargs="?", type=Path, default=Path("PCIe_to_M2.kicad_pcb"))
    parser.add_argument("dxf", nargs="?", type=Path, default=Path("SPEC-PCIE-to-M.2.dxf"))
    args = parser.parse_args()
    pcb_outline, pcb_holes = read_board(args.pcb); dxf_outline, dxf_holes = parse_dxf(args.dxf)
    match(pcb_outline, dxf_outline, same_shape, "outline geometry"); match(dxf_outline, pcb_outline, same_shape, "outline geometry")
    match(pcb_holes, dxf_holes, same_hole, "mechanical hole"); match(dxf_holes, pcb_holes, same_hole, "mechanical hole")
    check_closed(dxf_outline)
    points = [p for item in dxf_outline for p in item[-2:]]
    bounds = (min(p[0] for p in points), min(p[1] for p in points), max(p[0] for p in points), max(p[1] for p in points))
    if any(abs(a - b) > TOL for a, b in zip(bounds, BOUNDS)): raise RuntimeError(f"Unexpected bounds: {bounds}, expected {BOUNDS}")
    contract = {(kind, round(c[0], 2), round(c[1], 2), round(d, 2)) for kind, c, d in pcb_holes}
    if contract != HOLE_CONTRACT: raise RuntimeError(f"Unexpected mechanical-hole contract: {contract}")
    shapes, holes = Counter(i[0] for i in dxf_outline), Counter(i[0] for i in dxf_holes)
    print(f"mechanical-sync: PASS; PCB<->DXF matched; lines={shapes['LINE']}; arcs={shapes['ARC']}; bounds=99.300 x 38.000 mm; PTH={holes['PTH']}; NPTH={holes['NPTH']}; closed=yes")


if __name__ == "__main__": main()
