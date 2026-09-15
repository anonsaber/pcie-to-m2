#!/usr/bin/env python3
"""Move the 12 V In2 trunk away from B.Cu PCIe reference corridors."""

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


def add_track(board, net, start, end, layer):
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(1.00))
    track.SetLayer(layer)
    track.SetNet(net)
    board.Add(track)


def add_path(board, net, points, layer):
    for start, end in zip(points, points[1:]):
        add_track(board, net, start, end, layer)


def add_via(board, net, position):
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(point(*position))
    via.SetWidth(pcbnew.FromMM(0.80))
    via.SetDrill(pcbnew.FromMM(0.40))
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    via.SetNet(net)
    board.Add(via)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    net = find_net(board, "+12V")
    if net is None:
        raise RuntimeError("Missing +12V net")

    for item in list(board.Tracks()):
        if (
            not isinstance(item, pcbnew.PCB_VIA)
            and net_of(item) == "+12V"
            and item.GetLayer() == pcbnew.In2_Cu
        ):
            board.Delete(item)

    inner_one = (
        (50.65, 28.50),
        (51.50, 27.30),
        (53.50, 27.30),
        (54.50, 28.50),
        (92.00, 28.50),
    )
    inner_two = (
        (92.00, 28.50),
        (92.00, 0.70),
        (31.00, 0.70),
        (31.00, 2.00),
        (28.00, 2.00),
        (28.00, 0.70),
        (1.95, 0.70),
        (1.95, 20.40),
    )
    add_path(board, net, inner_one, pcbnew.In1_Cu)
    add_via(board, net, (92.00, 28.50))
    add_path(board, net, inner_two, pcbnew.In2_Cu)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
