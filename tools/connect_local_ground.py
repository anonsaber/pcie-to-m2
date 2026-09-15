#!/usr/bin/env python3
"""Connect buck-area GND pads to the two solid inner planes."""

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


def add_track(board, net, start, end, width_mm=0.30):
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(width_mm))
    track.SetLayer(pcbnew.F_Cu)
    track.SetNet(net)
    board.Add(track)


def add_via(board, net, position, diameter_mm=0.60, drill_mm=0.30):
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(point(*position))
    via.SetWidth(pcbnew.FromMM(diameter_mm))
    via.SetDrill(pcbnew.FromMM(drill_mm))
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

    # Short pad-to-via escapes for local capacitors and U1 pin 4.
    escapes = (
        ((5.10, 16.305), (5.80, 16.90)),
        ((4.85, 18.00), (5.70, 18.00)),
        ((4.85, 20.40), (5.70, 20.40)),
        ((11.70, 11.40), (12.45, 10.80)),
        ((12.80, 13.80), (13.35, 13.10)),
        ((10.60, 19.20), (11.30, 19.85)),
        ((14.95, 3.00), (14.95, 4.00)),
        ((18.95, 3.00), (18.95, 4.00)),
    )
    for pad_position, via_position in escapes:
        add_track(board, gnd, pad_position, via_position)
        add_via(board, gnd, via_position)

    # Tented thermal vias inside the RT8296A exposed GND pad.
    for via_position in (
        (7.30, 13.90),
        (8.10, 13.90),
        (7.30, 14.90),
        (8.10, 14.90),
    ):
        add_via(board, gnd, via_position, diameter_mm=0.60, drill_mm=0.30)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
