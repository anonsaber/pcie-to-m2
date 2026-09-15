#!/usr/bin/env python3
"""Add and fill continuous In1/In2 GND planes on a KiCad PCB."""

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


PLANE_NAMES = ("GND_L2", "GND_L3")


def mm(value):
    return pcbnew.FromMM(value)


def add_plane(board, net, layer, name, bounds):
    zone = pcbnew.ZONE(board)
    zone.SetLayer(layer)
    zone.SetNetCode(net.GetNetCode())
    zone.SetZoneName(name)
    zone.SetLocalClearance(mm(0.20))
    zone.SetMinThickness(mm(0.15))

    left, top, right, bottom = bounds
    outline = zone.Outline()
    outline.NewOutline()
    outline.Append(mm(left), mm(top))
    outline.Append(mm(right), mm(top))
    outline.Append(mm(right), mm(bottom))
    outline.Append(mm(left), mm(bottom))
    outline.Append(mm(left), mm(top))
    board.Add(zone)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    if any(zone.GetZoneName() in PLANE_NAMES for zone in board.Zones()):
        raise RuntimeError("Named GND planes already exist")

    gnd = find_net(board, "GND")
    if gnd is None:
        raise RuntimeError("Missing GND net")

    # The rectangle deliberately covers the full board envelope. KiCad clips
    # the filled copper to Edge.Cuts, including the PCIe keys and reliefs.
    bounds = (-0.5, -0.5, 99.799976, 38.5)
    add_plane(board, gnd, pcbnew.In1_Cu, PLANE_NAMES[0], bounds)
    add_plane(board, gnd, pcbnew.In2_Cu, PLANE_NAMES[1], bounds)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())

    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
