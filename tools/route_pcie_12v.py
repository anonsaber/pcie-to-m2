#!/usr/bin/env python3
"""Route PCIe-slot 12 V from both edge-connector sides to the buck input."""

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
    net = find_net(board, "+12V")
    if net is None:
        raise RuntimeError("Missing +12V net")

    # Join the five slot contacts while they are still inside the PCIe tongue,
    # then carry 12 V on In2.Cu through the narrow neck.  Keeping the long
    # trunk off F/B.Cu avoids cutting across the Gen3 differential pairs.
    bus_y = 28.50
    for x_mm in (48.65, 49.65, 50.65):
        add_track(board, net, (x_mm, bus_y), (x_mm, 34.55), 0.80, pcbnew.F_Cu)

    add_path(
        board,
        net,
        [(48.65, bus_y), (50.65, bus_y)],
        0.80,
        pcbnew.F_Cu,
    )

    # Back-side A2/A3 fingers join the same two vias.
    for x_mm in (49.65, 50.65):
        add_via(board, net, (x_mm, bus_y))
        add_track(board, net, (x_mm, bus_y), (x_mm, 34.55), 0.80, pcbnew.B_Cu)

    add_via(board, net, (1.95, 20.40))
    add_path(
        board,
        net,
        [
            (50.65, bus_y),
            (50.65, 22.50),
            (1.95, 22.50),
            (1.95, 20.40),
        ],
        1.00,
        pcbnew.In2_Cu,
    )

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
