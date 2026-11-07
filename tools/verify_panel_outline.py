#!/usr/bin/env python3
"""Fail closed unless a panel retains the main board's routed outline.

Only the straight shared edge from (0, 0) to (99.3, 0) may be replaced:
three edges extend it around the 32 mm process strip. Coordinates are KiCad
board coordinates, in nanometres. Arcs retain their midpoint and endpoints.
"""
from collections import Counter
from pathlib import Path
import sys

from kicad_runtime import ensure_pcbnew

ensure_pcbnew()
import pcbnew  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "PCIe_to_M2.kicad_pcb"
PANEL = ROOT / "fabrication/panel_top_edge/panel.kicad_pcb"


def point(p):
    return (p.x, p.y)


def line(a, b):
    return ("LINE", *sorted((a, b)))


def shapes(path):
    board = pcbnew.LoadBoard(str(path))
    if board is None:
        raise ValueError(f"cannot load {path}")
    out = Counter()
    for item in board.GetDrawings():
        if item.GetLayer() != pcbnew.Edge_Cuts:
            continue
        a, b = point(item.GetStart()), point(item.GetEnd())
        if item.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            key = line(a, b)
        elif item.GetShape() == pcbnew.SHAPE_T_ARC:
            key = ("ARC", *sorted((a, b)), point(item.GetArcMid()))
        else:
            raise ValueError(f"unsupported edge shape: {item.GetShapeStr()}")
        out[key] += 1
    return out


def mm(x, y):
    return (pcbnew.FromMM(x), pcbnew.FromMM(y))


try:
    original = shapes(MAIN)
    expected = original.copy()
    shared = line(mm(0, 0), mm(99.3, 0))
    if expected[shared] != 1:
        raise ValueError("main board shared straight edge is not unique")
    del expected[shared]
    for a, b in (((0, 0), (0, -32)), ((0, -32), (99.3, -32)),
                 ((99.3, -32), (99.3, 0))):
        expected[line(mm(*a), mm(*b))] += 1
    actual = shapes(PANEL)
    missing, extra = expected - actual, actual - expected
    if missing or extra:
        raise ValueError(f"outline mismatch: {sum(missing.values())} missing, "
                         f"{sum(extra.values())} unexpected edge shapes")
except (OSError, ValueError, RuntimeError) as exc:
    print(f"panel-outline: FAIL: {exc}")
    sys.exit(1)
print("panel-outline: PASS: original routed edges and arcs retained; process strip replaces only the shared straight edge")
