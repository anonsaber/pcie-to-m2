#!/usr/bin/env python3
"""Keep the ACT LED 3.3 V branch off the PCIe reference-plane layer."""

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


def add_track(board, net, start, end, width_mm=0.40):
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(width_mm))
    track.SetLayer(pcbnew.In1_Cu)
    track.SetNet(net)
    board.Add(track)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    net = find_net(board, "+3V3")
    if net is None:
        raise RuntimeError("Missing +3V3 net")

    for item in list(board.Tracks()):
        if (
            not isinstance(item, pcbnew.PCB_VIA)
            and net_of(item) == "+3V3"
            and item.GetLayer() == pcbnew.In2_Cu
        ):
            board.Delete(item)

    points = (
        (14.20, 6.80),
        (13.50, 6.10),
        (13.50, 0.70),
        (9.20, 0.70),
        (9.20, 16.80),
        (6.40, 18.30),
    )
    for start, end in zip(points, points[1:]):
        add_track(board, net, start, end)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
