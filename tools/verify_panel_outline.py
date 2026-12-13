#!/usr/bin/env python3
"""Fail closed unless a panel retains the main board's routed outline and
includes the expected top-edge routing slots, tooling holes, fiducials, and
mousebite tabs.

Only the straight shared edge from (0, 0) to (99.3, 0) may be replaced:
19 segments extend it around the 32 mm process strip with 2.0 mm routing slots
at Y in [-2.5, -0.5] leaving 3x 6.0 mm breakaway tabs. Coordinates are KiCad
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

W, Y_TOP, Y0 = 99.3, -0.25, -32.25
SLOT_Y_TOP, SLOT_Y_BOT = -0.5, -2.5
TAB_SPANS = ((12.0, 18.0), (46.65, 52.65), (81.3, 87.3))
MOUSEBITE_Y = -0.60

EXPECTED_PANEL_FPS = {
    "TOOL1": ("Custom:Panel_ToolingHole_2.0mm_NPTH", 5.0, -27.0),
    "TOOL2": ("Custom:Panel_ToolingHole_2.0mm_NPTH", 94.3, -27.0),
    "TOOL3": ("Custom:Panel_ToolingHole_2.0mm_NPTH", 5.0, -5.0),
    "TOOL4": ("Custom:Panel_ToolingHole_2.0mm_NPTH", 94.3, -5.0),
    "FID1": ("Custom:Panel_Fiducial_1.0mm", 12.0, -27.0),
    "FID2": ("Custom:Panel_Fiducial_1.0mm", 87.3, -27.0),
    "FID3": ("Custom:Panel_Fiducial_1.0mm", 12.0, -5.0),
    "MB1": ("Custom:Panel_Mousebite_5x0.5mm_P1.0mm", 15.0, MOUSEBITE_Y),
    "MB2": ("Custom:Panel_Mousebite_5x0.5mm_P1.0mm", 49.65, MOUSEBITE_Y),
    "MB3": ("Custom:Panel_Mousebite_5x0.5mm_P1.0mm", 84.3, MOUSEBITE_Y),
}


def point(p):
    return (p.x, p.y)


def line(a, b):
    return ("LINE", *sorted((a, b)))


def mm(x, y):
    return (pcbnew.FromMM(x), pcbnew.FromMM(y))


def panel_edge_segments():
    (t0a, t0b), (t1a, t1b), (t2a, t2b) = TAB_SPANS
    segs = [
        ((0.0, Y_TOP), (0.0, SLOT_Y_TOP)),
        ((0.0, SLOT_Y_TOP), (t0a, SLOT_Y_TOP)),
        ((t0a, SLOT_Y_TOP), (t0a, SLOT_Y_BOT)),
        ((t0a, SLOT_Y_BOT), (0.0, SLOT_Y_BOT)),
        ((0.0, SLOT_Y_BOT), (0.0, Y0)),
        ((0.0, Y0), (W, Y0)),
        ((W, Y0), (W, SLOT_Y_BOT)),
        ((W, SLOT_Y_BOT), (t2b, SLOT_Y_BOT)),
        ((t2b, SLOT_Y_BOT), (t2b, SLOT_Y_TOP)),
        ((t2b, SLOT_Y_TOP), (W, SLOT_Y_TOP)),
        ((W, SLOT_Y_TOP), (W, Y_TOP)),
    ]
    for xa, xb in ((t0b, t1a), (t1b, t2a)):
        segs.extend([
            ((xa, SLOT_Y_TOP), (xb, SLOT_Y_TOP)),
            ((xb, SLOT_Y_TOP), (xb, SLOT_Y_BOT)),
            ((xb, SLOT_Y_BOT), (xa, SLOT_Y_BOT)),
            ((xa, SLOT_Y_BOT), (xa, SLOT_Y_TOP)),
        ])
    return segs


def shapes(board):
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


try:
    main_board = pcbnew.LoadBoard(str(MAIN))
    panel_board = pcbnew.LoadBoard(str(PANEL))
    if main_board is None or panel_board is None:
        raise ValueError("cannot load main or panel board")

    expected = shapes(main_board)
    shared = line(mm(0, Y_TOP), mm(99.3, Y_TOP))
    if expected[shared] != 1:
        raise ValueError("main board shared straight edge is not unique")
    del expected[shared]
    for a, b in panel_edge_segments():
        expected[line(mm(*a), mm(*b))] += 1

    actual = shapes(panel_board)
    missing, extra = expected - actual, actual - expected
    if missing or extra:
        raise ValueError(f"outline mismatch: {sum(missing.values())} missing, "
                         f"{sum(extra.values())} unexpected edge shapes")

    fps = {fp.GetReference(): fp for fp in panel_board.GetFootprints()}
    for ref, (fpid, ex, ey) in EXPECTED_PANEL_FPS.items():
        if ref not in fps:
            raise ValueError(f"missing panel footprint: {ref}")
        fp = fps[ref]
        pos = point(fp.GetPosition())
        if pos != mm(ex, ey):
            raise ValueError(f"{ref} position mismatch: got {pos}, expected {mm(ex, ey)}")
        if fp.GetFPIDAsString() != fpid:
            raise ValueError(f"{ref} FPID mismatch: got {fp.GetFPIDAsString()}, expected {fpid}")
        if not fp.IsExcludedFromBOM() or not fp.IsExcludedFromPosFiles():
            raise ValueError(f"{ref} must be excluded from BOM and CPL")
except (OSError, ValueError, RuntimeError) as exc:
    print(f"panel-outline: FAIL: {exc}")
    sys.exit(1)

print("panel-outline: PASS: original routed edges/arcs retained; 19 routing-slot/strip edges and 10 panel footprints (4 tooling, 3 fiducials, 3 mousebite tabs) verified")
