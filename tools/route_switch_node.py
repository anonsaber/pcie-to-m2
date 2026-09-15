#!/usr/bin/env python3
"""Route the RT8296A SW node with a short wide B.Cu transfer."""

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


def add_track(board, net, start, end, width_mm, layer):
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(width_mm))
    track.SetLayer(layer)
    track.SetNet(net)
    board.Add(track)


def add_path(board, net, points, width_mm, layer):
    for start, end in zip(points, points[1:]):
        add_track(board, net, start, end, width_mm, layer)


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
    net = find_net(board, "SW")
    if net is None:
        raise RuntimeError("Missing SW net")
    if any(net_of(track) == "SW" for track in board.GetTracks()):
        raise RuntimeError("SW already has routed copper")

    lower_via = (4.40, 15.40)
    upper_via = (6.50, 9.50)
    add_path(board, net, [(5.10, 15.035), lower_via], 0.80, pcbnew.F_Cu)
    add_via(board, net, lower_via)
    add_path(
        board,
        net,
        [lower_via, (5.30, 13.80), (5.30, 10.50), upper_via],
        1.00,
        pcbnew.B_Cu,
    )
    add_via(board, net, upper_via)
    add_path(board, net, [upper_via, (5.00, 9.80)], 0.80, pcbnew.F_Cu)
    add_path(board, net, [upper_via, (7.20, 8.80), (8.95, 7.80)], 1.00, pcbnew.F_Cu)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
