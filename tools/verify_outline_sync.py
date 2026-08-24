#!/usr/bin/env python3
"""Cross-check a KiCad Edge.Cuts outline against a synchronized ASCII DXF."""

from collections import Counter
from pathlib import Path
import argparse
import math
import os
import sys

KICAD_ROOT = Path("/Applications/KiCad/KiCad.app/Contents")
KICAD_PYTHON = KICAD_ROOT / "Frameworks/Python.framework/Versions/3.9/bin/python3.9"
KICAD_SITE = KICAD_ROOT / "Frameworks/Python.framework/Versions/3.9/lib/python3.9/site-packages"
if os.environ.get("PCIE_M2_KICAD_PYTHON") != "1":
    if not KICAD_PYTHON.exists():
        raise SystemExit(
            "KiCad Python not found. Run this audit on a machine with KiCad installed: "
            f"{KICAD_PYTHON}"
        )
    env = dict(os.environ, PCIE_M2_KICAD_PYTHON="1")
    os.execve(str(KICAD_PYTHON), [str(KICAD_PYTHON), *sys.argv], env)
sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402


TOLERANCE_MM = 0.002


def xy(point):
    return (pcbnew.ToMM(point.x), pcbnew.ToMM(point.y))


def distance(first, second):
    return math.hypot(first[0] - second[0], first[1] - second[1])


def ordered_endpoints(first, second):
    return tuple(sorted((first, second)))


def parse_dxf(path):
    lines = path.read_text(errors="strict").splitlines()
    if len(lines) % 2:
        raise RuntimeError("DXF contains an incomplete group-code pair")
    pairs = [(code.strip(), value.strip()) for code, value in zip(lines[0::2], lines[1::2])]

    entities = []
    current = None
    in_entities = False
    for code, value in pairs:
        if code == "2" and value == "ENTITIES":
            in_entities = True
            continue
        if not in_entities:
            continue
        if code == "0":
            if current is not None:
                entities.append(current)
            if value == "ENDSEC":
                break
            current = {"type": value, "data": {}}
        elif current is not None:
            current["data"].setdefault(code, []).append(value)

    geometry = []
    for entity in entities:
        kind = entity["type"]
        data = entity["data"]
        if kind == "LINE":
            start = (float(data["10"][0]), -float(data["20"][0]))
            end = (float(data["11"][0]), -float(data["21"][0]))
            geometry.append(("LINE", *ordered_endpoints(start, end)))
        elif kind == "ARC":
            center = (float(data["10"][0]), -float(data["20"][0]))
            radius = float(data["40"][0])
            angles = (float(data["50"][0]), float(data["51"][0]))
            endpoints = []
            for angle in angles:
                radians = math.radians(angle)
                raw = (
                    float(data["10"][0]) + radius * math.cos(radians),
                    float(data["20"][0]) + radius * math.sin(radians),
                )
                endpoints.append((raw[0], -raw[1]))
            geometry.append(("ARC", center, radius, *ordered_endpoints(*endpoints)))
        else:
            raise RuntimeError(f"Unexpected DXF entity in synchronized outline: {kind}")
    return geometry


def read_kicad_outline(path):
    board = pcbnew.LoadBoard(str(path.resolve()))
    geometry = []
    for drawing in board.GetDrawings():
        if drawing.GetLayer() != pcbnew.Edge_Cuts:
            continue
        if drawing.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            geometry.append(("LINE", *ordered_endpoints(xy(drawing.GetStart()), xy(drawing.GetEnd()))))
        elif drawing.GetShape() == pcbnew.SHAPE_T_ARC:
            geometry.append(
                (
                    "ARC",
                    xy(drawing.GetCenter()),
                    pcbnew.ToMM(drawing.GetRadius()),
                    *ordered_endpoints(xy(drawing.GetStart()), xy(drawing.GetEnd())),
                )
            )
        else:
            raise RuntimeError(f"Unsupported Edge.Cuts shape: {drawing.GetShapeStr()}")
    return geometry


def same_entity(first, second):
    if first[0] != second[0]:
        return False
    if first[0] == "LINE":
        return distance(first[1], second[1]) <= TOLERANCE_MM and distance(first[2], second[2]) <= TOLERANCE_MM
    return (
        distance(first[1], second[1]) <= TOLERANCE_MM
        and abs(first[2] - second[2]) <= TOLERANCE_MM
        and distance(first[3], second[3]) <= TOLERANCE_MM
        and distance(first[4], second[4]) <= TOLERANCE_MM
    )


def match_geometry(source, target):
    remaining = list(target)
    for entity in source:
        match = next((index for index, candidate in enumerate(remaining) if same_entity(entity, candidate)), None)
        if match is None:
            raise RuntimeError(f"No matching geometry for {entity}")
        remaining.pop(match)
    if remaining:
        raise RuntimeError(f"DXF contains {len(remaining)} extra outline entities")


def check_closed(geometry):
    points = []
    for entity in geometry:
        points.extend(entity[-2:])
    unmatched = list(points)
    while unmatched:
        point = unmatched.pop()
        matches = [index for index, candidate in enumerate(unmatched) if distance(point, candidate) <= TOLERANCE_MM]
        if len(matches) != 1:
            raise RuntimeError(f"Outline endpoint does not have exactly one mate: {point}")
        unmatched.pop(matches[0])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pcb", nargs="?", type=Path, default=Path("PCIe_to_M2.kicad_pcb"))
    parser.add_argument("dxf", nargs="?", type=Path, default=Path("SPEC-PCIE-to-M.2.dxf"))
    args = parser.parse_args()

    pcb = read_kicad_outline(args.pcb)
    dxf = parse_dxf(args.dxf)
    match_geometry(pcb, dxf)
    match_geometry(dxf, pcb)
    check_closed(dxf)

    kinds = Counter(entity[0] for entity in dxf)
    points = [point for entity in dxf for point in entity[-2:]]
    bounds = (
        min(point[0] for point in points),
        min(point[1] for point in points),
        max(point[0] for point in points),
        max(point[1] for point in points),
    )
    expected = (0.0, 0.0, 110.0, 38.0)
    if any(abs(actual - wanted) > TOLERANCE_MM for actual, wanted in zip(bounds, expected)):
        raise RuntimeError(f"Unexpected outline bounds: {bounds}, expected {expected}")

    print(
        "outline-sync: PASS; "
        f"PCB->DXF and DXF->PCB matched; lines={kinds['LINE']}; arcs={kinds['ARC']}; "
        f"bounds={bounds[2] - bounds[0]:.3f} x {bounds[3] - bounds[1]:.3f} mm; closed=yes"
    )


if __name__ == "__main__":
    main()
