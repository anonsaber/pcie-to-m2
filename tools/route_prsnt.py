#!/usr/bin/env python3
"""Route the PCIe PRSNT# strap around the high-speed bundle."""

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
    prsnt = find_net(board, "PRSNT#")
    if prsnt is None:
        raise RuntimeError("Missing PRSNT# net")

    # Leave A1 on its native B.Cu side, then cross the board-outline recess on
    # F.Cu above the recess and below the high-speed bundle.
    add_track(board, prsnt, (48.65, 32.40), (48.65, 27.50), pcbnew.B_Cu)
    add_via(board, prsnt, (48.65, 27.50))
    add_path(board, prsnt, [(48.65, 27.50), (48.65, 24.80), (27.80, 24.80)], pcbnew.F_Cu)

    # A short In1 drop at x=27.8 mm is left of every long F.Cu PCIe trunk
    # (offset from 27.6 to keep >=0.25 mm copper clearance to the enlarged H6 peg hole).
    add_via(board, prsnt, (27.80, 24.80))
    add_track(board, prsnt, (27.80, 24.80), (27.80, 18.00), pcbnew.In1_Cu)
    add_via(board, prsnt, (27.80, 18.00))

    # The B.Cu y=18 mm corridor lies between PET1 and PET2. Move beyond the
    # rightmost PCIe fanout before returning toward the edge connector.
    add_path(
        board,
        prsnt,
        [
            (27.80, 18.00),
            (42.50, 18.00),
            (43.20, 17.20),
            (43.80, 17.20),
            (44.50, 18.00),
            (81.00, 18.00),
            (81.00, 28.00),
        ],
        pcbnew.B_Cu,
    )
    add_via(board, prsnt, (81.00, 28.00))
    add_path(board, prsnt, [(81.00, 28.00), (81.20, 31.20), (80.65, 32.40)], pcbnew.F_Cu)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
