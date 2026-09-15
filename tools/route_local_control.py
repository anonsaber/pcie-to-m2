#!/usr/bin/env python3
"""Route short, local buck-control and LED nets without touching PCIe lanes."""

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


def add_path(board, net_name, points, width_mm=0.20):
    net = find_net(board, net_name)
    if net is None:
        raise RuntimeError(f"Missing board net: {net_name}")
    if any(net_of(track) == net_name for track in board.GetTracks()):
        raise RuntimeError(f"Net already has routed copper: {net_name}")

    for start, end in zip(points, points[1:]):
        track = pcbnew.PCB_TRACK(board)
        track.SetStart(point(*start))
        track.SetEnd(point(*end))
        track.SetWidth(pcbnew.FromMM(width_mm))
        track.SetLayer(pcbnew.F_Cu)
        track.SetNet(net)
        board.Add(track)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))

    add_path(board, "ACT_LED_A", [(5.80, 24.70), (6.70, 24.70)])
    add_path(board, "BS", [(5.10, 12.495), (5.00, 11.40)])
    add_path(board, "SS", [(10.30, 12.495), (10.10, 11.40)])
    add_path(board, "EN", [(10.30, 13.765), (11.00, 13.765), (12.00, 12.60)])

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
