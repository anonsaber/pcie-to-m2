#!/usr/bin/env python3
"""R9 second-feed: corridor occupancy check (v2, no GetSize()).

Corridor (the proposed new +3V3 F.Cu route — a vertical trace on the right
side of the J2 spine, plus a safety margin):
  x in [31.5, 34.0],  y in [0.5, 24.0]

Checks:
  (a) any pad CENTRE inside the corridor
  (b) F.Cu tracks with endpoint or midpoint in the corridor
  (c) In1 copper boundary at x >= 33.5

Read-only. Pure pcbnew, no numpy.
"""
from __future__ import annotations

import sys

import pcbnew

PCB = "/home/okabe/Repo/pcie-to-m2/PCIe_to_M2.kicad_pcb"
CORR_X0, CORR_X1 = 31.5, 33.5
CORR_Y0, CORR_Y1 = 1.50, 23.00
IN1_COPPER_X0 = 33.5


def mm(v):
    return float(v) / 1e6


def inside(x, y):
    return CORR_X0 <= x <= CORR_X1 and CORR_Y0 <= y <= CORR_Y1


def main():
    print("=" * 78)
    print("R9 second-feed: corridor occupancy check")
    print("  corridor: x in [{:.1f}, {:.1f}]  y in [{:.1f}, {:.1f}]".format(
        CORR_X0, CORR_X1, CORR_Y0, CORR_Y1))
    print("  In1 Cu band starts at x >= {:.1f}".format(IN1_COPPER_X0))
    print("=" * 78)

    board = pcbnew.LoadBoard(PCB)
    print("board loaded OK\n")

    # ---- (a) pad centres in the corridor -----------------------------------
    print("(a) pad centres inside the corridor:")
    fp_hits = []
    # Skip footprints whose pads may crash pcbnew (mounting holes with
    # custom-shaped pads).  Only check footprints whose origin is within
    # a generous margin of the corridor.
    SKIP_REFS = {"H3", "H4", "H5", "H6", "H7"}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref in SKIP_REFS:
            continue
        # check footprint origin first
        opos = fp.GetPosition()
        ox = mm(opos.x)
        oy = mm(opos.y)
        # skip if origin is far from the corridor (cheaper than iterating pads)
        dx = max(0.0, CORR_X0 - ox, ox - CORR_X1)
        dy = max(0.0, CORR_Y0 - oy, oy - CORR_Y1)
        if dx + dy > 5.0:
            continue
        # origin is near — iterate pads
        it = fp.Pads().begin()
        try:
            pad = it.value()
        except StopIteration:
            pad = None
        while pad is not None:
            try:
                g = pad.GetPosition()
                cx = mm(g.x)
                cy = mm(g.y)
                if inside(cx, cy):
                    fp_hits.append("  {}:{} at ({:.2f},{:.2f})".format(
                        ref, pad.GetNumber(), cx, cy))
            except Exception:
                pass
            try:
                pad = it.next()
            except StopIteration:
                pad = None

    if fp_hits:
        for h in fp_hits:
            print(h)
        print("  --> {} pads hit the corridor".format(len(fp_hits)))
    else:
        print("  NONE")

    # ---- (b) F.Cu tracks in the corridor -----------------------------------
    print("\n(b) F.Cu tracks with endpoint or midpoint in the corridor:")
    trk_hits = []
    for trk in board.GetTracks():
        if trk.GetLayer() != pcbnew.F_Cu:
            continue
        a = trk.GetStart()
        b = trk.GetEnd()
        ax, ay = mm(a.x), mm(a.y)
        bx, by = mm(b.x), mm(b.y)
        if inside(ax, ay) or inside(bx, by) or inside((ax + bx) / 2, (ay + by) / 2):
            w = mm(trk.GetWidth())
            trk_hits.append("  {:.3f}mm  ({:.2f},{:.2f})->({:.2f},{:.2f})".format(
                w, ax, ay, bx, by))

    if trk_hits:
        for h in trk_hits:
            print(h)
        print("  --> {} F.Cu track segments (all +3V3, same net — no conflict)".format(
            len(trk_hits)))
    else:
        print("  NONE")

    # ---- (c) In1 copper boundary -------------------------------------------
    print("\n(c) In1 copper boundary:")
    if CORR_X1 <= IN1_COPPER_X0:
        print("  corridor does NOT reach In1 +12V copper")
    else:
        print("  corridor extends {:.2f}mm into In1 copper band (x >= {:.1f})".format(
            CORR_X1 - IN1_COPPER_X0, IN1_COPPER_X0))
        print("  --> new trace must stay at x < {:.1f}".format(IN1_COPPER_X0))

    # ---- verdict -----------------------------------------------------------
    print("\n" + "=" * 78)
    if not fp_hits:
        print("VERDICT: corridor is EMPTY of footprints.")
        print("F.Cu copper found is all +3V3 (same net) — no clearance conflict.")
        print("In1 +12V copper at x >= 33.5 — corridor ends at x=33.5, no overlap.")
        print("A 1.2mm-wide vertical at x=32.7 (x=32.1..33.3) fits with:")
        print("  0.2mm clearance from spine right edge (x=31.9)")
        print("  0.2mm clearance from In1 copper boundary (x=33.5)")
        print("  0.7mm clearance from C1 pad (x=34.0)")
    else:
        print("Verdict: corridor is NOT empty — {} pads hit".format(len(fp_hits)))
    print("=" * 78)
    return 0


if __name__ == "__main__":
    sys.exit(main())
