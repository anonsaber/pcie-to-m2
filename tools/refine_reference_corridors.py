#!/usr/bin/env python3
"""Move PERST#/PEWAKE# corridors away from adjacent-layer PCIe routes."""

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


def add_path(board, net, points, layer):
    for start, end in zip(points, points[1:]):
        add_track(board, net, start, end, layer)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    nets = {name: find_net(board, name) for name in ("PERST#", "PEWAKE#")}
    if any(net is None for net in nets.values()):
        raise RuntimeError("Missing sideband net")

    for item in list(board.Tracks()):
        if not isinstance(item, pcbnew.PCB_VIA) and net_of(item) in nets:
            board.Delete(item)

    perst = nets["PERST#"]
    add_path(
        board,
        perst,
        [(29.1249, 11.00), (30.20, 11.00), (30.20, 12.00), (30.50, 12.00)],
        pcbnew.F_Cu,
    )
    add_path(
        board,
        perst,
        [
            (30.50, 12.00),
            (31.00, 12.50),
            (31.00, 24.20),
            (31.65, 24.85),
            (49.50, 24.85),
            (49.50, 27.40),
            (57.90, 27.40),
        ],
        pcbnew.In1_Cu,
    )
    add_path(board, perst, [(57.90, 27.40), (58.65, 28.30), (58.65, 32.40)], pcbnew.B_Cu)

    pewake = nets["PEWAKE#"]
    add_path(
        board,
        pewake,
        [(29.1249, 10.00), (30.20, 10.00), (30.20, 9.00), (30.50, 9.00)],
        pcbnew.F_Cu,
    )
    add_path(
        board,
        pewake,
        [
            (30.50, 9.00),
            (31.60, 9.70),
            (31.60, 24.00),
            (32.00, 24.40),
            (50.50, 24.40),
            (50.50, 26.60),
            (59.00, 26.60),
            (59.00, 26.40),
        ],
        pcbnew.In1_Cu,
    )
    add_path(board, pewake, [(59.00, 26.40), (58.65, 27.00), (58.65, 32.40)], pcbnew.F_Cu)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
