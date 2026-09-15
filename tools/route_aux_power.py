#!/usr/bin/env python3
"""Route the quiet-area 3.3 V feedback and activity-LED branches."""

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
    rail_3v3 = find_net(board, "+3V3")
    if rail_3v3 is None:
        raise RuntimeError("Missing +3V3 net")

    # Bring 3.3 V into the quiet left-side support-component area.
    add_track(board, rail_3v3, (13.05, 6.80), (14.20, 6.80), 0.40, pcbnew.F_Cu)
    add_via(board, rail_3v3, (14.20, 6.80))
    add_path(
        board,
        rail_3v3,
        [(14.20, 6.80), (15.00, 6.80), (15.00, 18.30), (6.40, 18.30)],
        0.40,
        pcbnew.In2_Cu,
    )
    add_via(board, rail_3v3, (6.40, 18.30))
    add_track(board, rail_3v3, (6.40, 18.30), (6.40, 19.20), 0.30, pcbnew.F_Cu)

    # Continue to the activity LED on B.Cu, clear of the left-side buck parts.
    add_path(
        board,
        rail_3v3,
        [(6.40, 18.30), (7.00, 20.00), (7.00, 23.80), (4.20, 23.80)],
        0.30,
        pcbnew.B_Cu,
    )
    add_via(board, rail_3v3, (4.20, 23.80))
    add_track(board, rail_3v3, (4.20, 23.80), (4.20, 24.70), 0.30, pcbnew.F_Cu)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
