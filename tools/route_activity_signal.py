#!/usr/bin/env python3
"""Route the M.2 DAS/DSS# activity signal to the indicator LED."""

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
    track.SetWidth(pcbnew.FromMM(0.20))
    track.SetLayer(layer)
    track.SetNet(net)
    board.Add(track)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    net = find_net(board, "DAS_DSS#")
    if net is None:
        raise RuntimeError("Missing DAS_DSS# net")

    add_track(board, net, (29.1249, 21.00), (30.40, 21.00), pcbnew.F_Cu)
    add_track(board, net, (30.40, 21.00), (30.40, 21.50), pcbnew.F_Cu)
    for position in ((30.40, 21.50), (8.30, 25.70)):
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(point(*position))
        via.SetWidth(pcbnew.FromMM(0.60))
        via.SetDrill(pcbnew.FromMM(0.30))
        via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        via.SetNet(net)
        board.Add(via)

    inner_points = (
        (30.40, 21.50),
        (28.50, 24.50),
        (28.50, 26.60),
        (8.30, 26.60),
        (8.30, 25.70),
    )
    for start, end in zip(inner_points, inner_points[1:]):
        add_track(board, net, start, end, pcbnew.In1_Cu)
    add_track(board, net, (8.30, 25.70), (8.30, 24.70), pcbnew.F_Cu)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
