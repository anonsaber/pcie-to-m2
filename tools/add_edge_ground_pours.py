#!/usr/bin/env python3
"""Add local F/B ground pours around the PCIe edge-connector launch."""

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


ZONE_NAMES = ("J1_GND_TOP", "J1_GND_BOTTOM")


def mm(value):
    return pcbnew.FromMM(value)


def add_zone(board, net, layer, name):
    zone = pcbnew.ZONE(board)
    zone.SetLayer(layer)
    zone.SetNetCode(net.GetNetCode())
    zone.SetZoneName(name)
    zone.SetLocalClearance(mm(0.50))
    zone.SetMinThickness(mm(0.15))

    outline = zone.Outline()
    outline.NewOutline()
    for x_mm, y_mm in (
        (47.80, 27.00),
        (82.30, 27.00),
        (82.30, 38.20),
        (47.80, 38.20),
        (47.80, 27.00),
    ):
        outline.Append(mm(x_mm), mm(y_mm))
    board.Add(zone)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    if any(zone.GetZoneName() in ZONE_NAMES for zone in board.Zones()):
        raise RuntimeError("J1 ground pours already exist")

    gnd = find_net(board, "GND")
    if gnd is None:
        raise RuntimeError("Missing GND net")

    add_zone(board, gnd, pcbnew.F_Cu, ZONE_NAMES[0])
    add_zone(board, gnd, pcbnew.B_Cu, ZONE_NAMES[1])
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())

    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
