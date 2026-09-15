#!/usr/bin/env python3
"""Add short M.2 ground escapes and stitching vias."""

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


def add_track(board, net, start, end, width_mm=0.25):
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(width_mm))
    track.SetLayer(pcbnew.F_Cu)
    track.SetNet(net)
    board.Add(track)


def add_path(board, net, points):
    for start, end in zip(points, points[1:]):
        add_track(board, net, start, end)


def add_via(board, net, position):
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(point(*position))
    via.SetWidth(pcbnew.FromMM(0.60))
    via.SetDrill(pcbnew.FromMM(0.30))
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    via.SetNet(net)
    board.Add(via)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    gnd = find_net(board, "GND")
    if gnd is None:
        raise RuntimeError("Missing GND net")

    # The centre of the connector is free of signal fanout.  Gather all ground
    # pads there on F.Cu and use only two through vias, positioned between the
    # horizontal B.Cu differential corridors.
    bus_x = 23.00
    add_track(board, gnd, (bus_x, 4.25), (bus_x, 24.00))
    add_via(board, gnd, (bus_x, 8.50))
    add_via(board, gnd, (bus_x, 24.00))

    left_ground_y = (
        23.2499, 22.7498, 21.2499, 19.7498, 18.2497, 16.7498,
        15.2497, 13.7498, 12.2497, 10.7498, 9.2499,
        5.7498, 5.25, 4.7498,
    )
    for y_mm in left_ground_y:
        add_track(board, gnd, (21.5751, y_mm), (bus_x, y_mm))

    add_path(board, gnd, [(22.35, 24.35), (bus_x, 24.00)])
    add_path(board, gnd, [(22.35, 3.65), (bus_x, 4.25)])

    # The lone even-side ground crosses only the empty connector centre.
    add_track(board, gnd, (29.1249, 10.5001), (bus_x, 10.5001))

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
