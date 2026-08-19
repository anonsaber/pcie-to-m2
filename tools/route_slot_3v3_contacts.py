#!/usr/bin/env python3
"""Join the unused PCIe-slot 3.3 V contacts locally without feeding the load."""

from pathlib import Path
import argparse
import sys

KICAD_SITE = Path(
    "/Applications/KiCad/KiCad.app/Contents/Frameworks/"
    "Python.framework/Versions/3.9/lib/python3.9/site-packages"
)
sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402


def point(x_mm, y_mm):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x_mm), pcbnew.FromMM(y_mm))


def add_track(board, net, start, end, layer):
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(0.40))
    track.SetLayer(layer)
    track.SetNet(net)
    board.Add(track)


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
    net = board.FindNet("PCIE_3V3_SLOT")
    if net is None:
        raise RuntimeError("Missing PCIE_3V3_SLOT net")

    bus_y = 28.50
    for x_mm in (55.65, 57.65):
        add_track(board, net, (x_mm, 34.55), (x_mm, bus_y), pcbnew.F_Cu)
    add_track(board, net, (55.65, bus_y), (57.65, bus_y), pcbnew.F_Cu)

    for x_mm in (56.65, 57.65):
        add_track(board, net, (x_mm, 34.55), (x_mm, bus_y), pcbnew.B_Cu)
        add_via(board, net, (x_mm, bus_y))

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
