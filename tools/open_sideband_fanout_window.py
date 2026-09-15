#!/usr/bin/env python3
"""Add a U-shaped gap in the M.2 3.3 V rail for sideband fanout."""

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


def point(x_mm, y_mm):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x_mm), pcbnew.FromMM(y_mm))


def mm_xy(position):
    return pcbnew.ToMM(position.x), pcbnew.ToMM(position.y)


def near(a, b, tolerance=0.001):
    return abs(a - b) <= tolerance


def add_track(board, net, start, end, width_mm=0.80):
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

    vertical = None
    for item in board.Tracks():
        if isinstance(item, pcbnew.PCB_VIA) or net_of(item) != "+3V3":
            continue
        start = mm_xy(item.GetStart())
        end = mm_xy(item.GetEnd())
        if (near(start[0], 31.50) and near(end[0], 31.50)
                and {round(start[1], 2), round(end[1], 2)} == {1.50, 23.00}):
            vertical = item
            break
    if vertical is None:
        raise RuntimeError("Expected M.2 3.3 V rail at x=31.5 mm")

    vertical.SetStart(point(31.50, 1.50))
    vertical.SetEnd(point(31.50, 20.50))
    for start, end in (
        ((31.50, 20.50), (33.20, 20.50)),
        ((33.20, 20.50), (33.20, 22.50)),
        ((33.20, 22.50), (31.50, 22.50)),
        ((31.50, 22.50), (31.50, 23.00)),
    ):
        add_track(board, rail, start, end)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
