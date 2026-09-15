#!/usr/bin/env python3
"""Move the M.2 3.3 V distribution rail right to free sideband fanout space."""

from pathlib import Path
import argparse
import sys

KICAD_SITE = Path(
    "/Applications/KiCad/KiCad.app/Contents/Frameworks/"
    "Python.framework/Versions/3.9/lib/python3.9/site-packages"
)
sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402
from kicad_net_names import find_net, net_of


OLD_X = 30.50
NEW_X = 31.50


def point(x_mm, y_mm):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x_mm), pcbnew.FromMM(y_mm))


def xy(item, getter):
    p = getter()
    return pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)


def near(a, b, tolerance=0.001):
    return abs(a - b) <= tolerance


def add_track(board, net, start, end, width_mm):
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(width_mm))
    track.SetLayer(pcbnew.F_Cu)
    track.SetNet(net)
    board.Add(track)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    rail = find_net(board, "+3V3")
    if rail is None:
        raise RuntimeError("Missing +3V3 net")

    # Shift the original rail and every branch endpoint in place.  Avoiding
    # deletion also preserves the exact widths and connectivity of each track.
    moved = 0
    for item in board.Tracks():
        if isinstance(item, pcbnew.PCB_VIA) or net_of(item) != "+3V3":
            continue
        start = xy(item, item.GetStart)
        end = xy(item, item.GetEnd)
        changed = False
        if near(start[0], OLD_X):
            item.SetStart(point(NEW_X, start[1]))
            changed = True
        if near(end[0], OLD_X):
            item.SetEnd(point(NEW_X, end[1]))
            changed = True
        moved += int(changed)
    if moved != 10:
        raise RuntimeError(f"Expected to move 10 M.2 rail segments, moved {moved}")

    # This ordinary stitching via occupied the new rail corridor.  Move it
    # within the same open ground area; it has no component or signal role.
    shifted_ground_via = False
    for item in board.Tracks():
        if not isinstance(item, pcbnew.PCB_VIA) or net_of(item) != "GND":
            continue
        x_mm, y_mm = xy(item, item.GetPosition)
        if near(x_mm, 31.40) and near(y_mm, 6.70):
            item.SetPosition(point(33.50, 5.00))
            shifted_ground_via = True
            break
    if not shifted_ground_via:
        raise RuntimeError("Expected GND stitching via at (31.4, 6.7)")

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
