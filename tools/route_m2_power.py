#!/usr/bin/env python3
"""Route the 3.3 V M.2 rail and connect its four local decouplers."""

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


def add_track(board, net, start, end, width_mm, layer=pcbnew.F_Cu):
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(width_mm))
    track.SetLayer(layer)
    track.SetNet(net)
    board.Add(track)


def add_path(board, net, points, width_mm, layer=pcbnew.F_Cu):
    for start, end in zip(points, points[1:]):
        add_track(board, net, start, end, width_mm, layer)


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
    rail = find_net(board, "+3V3")
    gnd = find_net(board, "GND")
    if rail is None or gnd is None:
        raise RuntimeError("Missing +3V3 or GND net")

    # Put the positive pads of all four M.2 capacitors toward the board top.
    for reference in ("C3", "C4"):
        footprint = board.FindFootprintByReference(reference)
        if footprint is None:
            raise RuntimeError(f"Missing footprint: {reference}")
        footprint.SetOrientationDegrees(270.0)

    # Wide top rail from the buck output capacitor to a vertical J2 bus.
    add_path(board, rail, [(17.05, 1.50), (30.50, 1.50), (30.50, 23.00)], 0.80)
    for y_mm in (5.00, 5.50, 6.00, 19.00, 20.50, 22.50, 23.00):
        add_track(board, rail, (29.1249, y_mm), (30.50, y_mm), 0.40)

    # Short branches from the same rail to the four local decouplers.
    add_path(board, rail, [(30.50, 1.50), (34.00, 1.05), (38.00, 1.05)], 0.60)
    add_path(board, rail, [(38.00, 1.05), (42.00, 1.20), (46.00, 1.20)], 0.60)

    for pad_position, via_position in (
        ((34.00, 2.95), (34.00, 4.00)),
        ((38.00, 2.95), (38.00, 4.00)),
        ((42.00, 2.80), (42.00, 4.00)),
        ((46.00, 2.80), (46.00, 4.00)),
    ):
        add_track(board, gnd, pad_position, via_position, 0.30)
        add_via(board, gnd, via_position)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
