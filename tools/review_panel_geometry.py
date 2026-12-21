"""Reproduce Route A DFM measurements from an extracted native preview.

Run with gerbonara 1.6.3 and shapely 2.2.0. This is a targeted measurement
report for the 4.1.128 export, not a general CAM reader or release gate.
"""

import math
import re
import sys
from pathlib import Path

from gerbonara import GerberFile
from gerbonara.graphic_objects import Flash, Line, Region
from shapely import LineString, Point, Polygon, box, union_all


def drills(path):
    tools = {}
    holes = {}
    for line in path.read_text().splitlines():
        if m := re.fullmatch(r"T(\d+)C([.\d]+)", line):
            tools[m[1]] = float(m[2])
        elif m := re.fullmatch(r"T(\d+)", line):
            diameter = tools[m[1]]
        elif line.startswith("X"):
            xy = tuple(map(float, line[1:].split("Y")))
            if xy in holes:
                raise ValueError(f"Duplicate drill in {path}: {xy}")
            holes[xy] = diameter
    return holes


def layer(root, ext):
    g = GerberFile.open(next(root.glob("*." + ext)))
    if not all(o.polarity_dark and str(o.unit) == "mm" for o in g.objects):
        raise ValueError("Expected positive metric artwork")
    return g.objects


def flashes(objects):
    return {(o.x, o.y): o.aperture for o in objects if isinstance(o, Flash)}


def measure(root, *, check=False):
    npth = drills(root / "Drill_NPTH_Through.DRL")
    pth = drills(root / "Drill_PTH_Through.DRL")
    vias = drills(root / "Drill_PTH_Through_Via.DRL")
    if not vias.items() <= pth.items() or npth.keys() & pth.keys():
        raise ValueError("Inconsistent drill sets")
    print(f"NPTH {len(npth)}, PTH {len(pth)} including {len(vias)} vias")
    if check and (len(npth), len(pth), len(vias)) != (23, 142, 141):
        raise ValueError("Unexpected Route A drill counts")
    layers = {ext: layer(root, ext) for ext in ("GTL", "GBL", "G1", "G2")}
    for ext, objects in layers.items():
        pads = flashes(objects)
        missed = [xy for xy, d in npth.items() if getattr(pads.get(xy), "diameter", None) != d]
        if missed:
            raise ValueError(f"{ext} NPTH flash mismatch: {missed}")
        rings = [(pads[xy].diameter - d) / 2 for xy, d in pth.items()]
        print(f"{ext}: {len(npth)} exact NPTH flashes, min PTH ring {min(rings):.5f} mm")

        if check and round(min(rings), 6) < 0.150:
            raise ValueError(f"{ext}: PTH annular ring below 0.150 mm")

    gaps = []
    for (x, y), pad in flashes(layers["GTL"]).items():
        if (getattr(pad, "w", None), getattr(pad, "h", None)) != (1.55, 0.3):
            continue
        rect = box(x - pad.w / 2, y - pad.h / 2, x + pad.w / 2, y + pad.h / 2)
        for xy, d in npth.items():
            gap = rect.distance(Point(xy)) - d / 2
            if gap < 2.03:
                gaps.append((round(gap, 6), xy, (x, y)))
    for row in sorted(gaps):
        print("NPTH to contact (mm, hole, pad)", row)

    if check and sorted(round(gap, 2) for gap, _, _ in gaps) != [0.92, 1.17, 1.22, 1.47, 1.58, 1.83, 1.99]:
        raise ValueError("J2 fixture gap set changed")

    # A12 thermal and plane. Only the local straight boundary intersects
    # the historic tie. No negative polarity artwork is allowed above.
    tie = LineString([(61.65, -32.45), (61.65, -29.45)]).buffer(0.125)
    copper = []
    for o in layers["GBL"]:
        if isinstance(o, Region):
            copper.append(Polygon(o.outline).buffer(0))
        elif isinstance(o, Line) and o.x1 == o.x2 == 61.65 and o.y1 == -34.55:
            copper.append(LineString([(o.x1, o.y1), (o.x2, o.y2)]).buffer(o.aperture.diameter / 2))
    uncovered = tie.difference(union_all(copper)).area
    print("A12 tie uncovered area (mm^2)", uncovered)
    if check and uncovered != 0:
        raise ValueError("A12 historic tie footprint is no longer covered")

    # The mask macro uses a center rectangle swept by a circular tool.
    ap = flashes(layer(root, "GTS"))[8.3, -24.7]
    if ap.parameters != (0.46, -0.32, 0.27, 0.32, 0.27):
        raise ValueError("DACT1 mask macro changed")
    mask = box(7.98, -24.97, 8.62, -24.43).buffer(0.23)
    td, = [Polygon(o.outline) for o in layers["GTL"] if isinstance(o, Region)
           and math.isclose(min(y for x, y in o.outline), -25.595, abs_tol=1e-5)
           and math.isclose(min(x for x, y in o.outline), 8.054, abs_tol=1e-5)]
    gap = round(mask.distance(td), 5)
    print(f"DACT1 mask to td_0025 {gap:.5f} mm")
    if check and gap < 0.160:
        raise ValueError("DACT1 clearance below reviewed 0.160 mm")


if __name__ == "__main__":
    measure(Path(sys.argv[1]))
