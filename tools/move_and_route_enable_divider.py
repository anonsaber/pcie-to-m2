#!/usr/bin/env python3
"""Move REN1 into open space and route its EN and 12 V connections."""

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
    rail_12v = find_net(board, "+12V")
    en = find_net(board, "EN")
    if rail_12v is None or en is None:
        raise RuntimeError("Missing +12V or EN net")

    ren = next(fp for fp in board.GetFootprints() if fp.GetReference() == "REN1")
    ren.SetPosition(point(4.00, 4.00))
    ren.SetOrientationDegrees(0)

    # Replace the old EN route to the resistor's former position.
    for item in list(board.Tracks()):
        if not isinstance(item, pcbnew.PCB_VIA) and net_of(item) == "EN":
            board.Remove(item)
    add_track(board, en, (10.30, 13.765), (11.00, 13.765), 0.20, pcbnew.F_Cu)
    add_via(board, en, (11.00, 13.765))
    add_path(
        board,
        en,
        [(11.00, 13.765), (11.00, 2.00), (4.80, 2.00), (4.80, 3.20)],
        0.20,
        pcbnew.B_Cu,
    )
    add_via(board, en, (4.80, 3.20))
    add_track(board, en, (4.80, 3.20), (4.80, 4.00), 0.20, pcbnew.F_Cu)

    # The low-current divider feed uses the quiet left perimeter on B.Cu.
    add_track(board, rail_12v, (3.40, 13.765), (2.00, 13.00), 0.25, pcbnew.F_Cu)
    add_via(board, rail_12v, (2.00, 13.00))
    add_path(
        board,
        rail_12v,
        [
            (2.00, 13.00),
            (1.20, 12.20),
            (1.20, 4.00),
            (2.40, 4.00),
        ],
        0.25,
        pcbnew.B_Cu,
    )
    add_via(board, rail_12v, (2.40, 4.00))
    add_track(board, rail_12v, (2.40, 4.00), (3.20, 4.00), 0.25, pcbnew.F_Cu)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
