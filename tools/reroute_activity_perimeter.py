#!/usr/bin/env python3
"""Move DAS/DSS# away from the PCIe fanout by using the board perimeter."""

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


def add_track(board, net, start, end, layer, width_mm=0.20):
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(width_mm))
    track.SetLayer(layer)
    track.SetNet(net)
    board.Add(track)


def add_path(board, net, points, layer):
    for start, end in zip(points, points[1:]):
        add_track(board, net, start, end, layer)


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
    net = find_net(board, "DAS_DSS#")
    if net is None:
        raise RuntimeError("Missing DAS_DSS# net")

    for item in list(board.Tracks()):
        if net_of(item) == "DAS_DSS#":
            board.Delete(item)

    source_via = (30.40, 21.50)
    top_via = (29.50, 0.70)
    led_via = (8.30, 25.70)

    add_path(
        board,
        net,
        [(29.1249, 21.00), (30.40, 21.00), source_via],
        pcbnew.F_Cu,
    )
    add_via(board, net, source_via)
    add_path(
        board,
        net,
        [source_via, (29.50, 20.60), top_via],
        pcbnew.In1_Cu,
    )
    add_via(board, net, top_via)
    add_path(
        board,
        net,
        [top_via, (0.50, 0.70), (0.50, 24.70), (7.30, 24.70), led_via],
        pcbnew.B_Cu,
    )
    add_via(board, net, led_via)
    add_path(board, net, [led_via, (8.30, 24.70)], pcbnew.F_Cu)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
