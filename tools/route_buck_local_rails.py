#!/usr/bin/env python3
"""Route the local RT8296A input and output rail connections."""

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


def add_segments(board, net_name, paths, width_mm):
    net = find_net(board, net_name)
    if net is None:
        raise RuntimeError(f"Missing board net: {net_name}")
    if any(net_of(track) == net_name for track in board.GetTracks()):
        raise RuntimeError(f"Net already has routed copper: {net_name}")

    for points in paths:
        for start, end in zip(points, points[1:]):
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
    add_segments(
        board,
        "+12V",
        (
            [(5.10, 13.765), (3.40, 13.765), (3.40, 15.50), (1.95, 18.00)],
            [(1.95, 18.00), (1.95, 20.40)],
        ),
        width_mm=0.80,
    )
    add_segments(
        board,
        "+3V3",
        (
            [(13.45, 7.80), (13.05, 6.80), (13.05, 3.00)],
            [(13.05, 3.00), (13.05, 1.50), (17.05, 1.50), (17.05, 3.00)],
        ),
        width_mm=1.00,
    )

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
