#!/usr/bin/env python3
"""Route PERST# and PEWAKE# through a reviewed inner-layer corridor."""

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


TRACE_WIDTH_MM = 0.20
VIA_DIAMETER_MM = 0.60
VIA_DRILL_MM = 0.30


def point(x_mm, y_mm):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x_mm), pcbnew.FromMM(y_mm))


def add_track(board, net, start, end, layer):
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(TRACE_WIDTH_MM))
    track.SetLayer(layer)
    track.SetNet(net)
    board.Add(track)


def add_path(board, net, points, layer):
    for start, end in zip(points, points[1:]):
        add_track(board, net, start, end, layer)


def add_via(board, net, position):
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(point(*position))
    via.SetWidth(pcbnew.FromMM(VIA_DIAMETER_MM))
    via.SetDrill(pcbnew.FromMM(VIA_DRILL_MM))
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    via.SetNet(net)
    board.Add(via)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    perst = find_net(board, "PERST#")
    pewake = find_net(board, "PEWAKE#")
    gnd = find_net(board, "GND")
    if perst is None or pewake is None or gnd is None:
        raise RuntimeError("Missing PERST#, PEWAKE#, or GND net")

    # J2 front-layer escapes are staggered around the connector's GND pad row.
    add_path(
        board,
        perst,
        [(29.1249, 11.00), (30.20, 11.00), (30.20, 12.00), (30.50, 12.00)],
        pcbnew.F_Cu,
    )
    add_via(board, perst, (30.50, 12.00))
    add_path(
        board,
        pewake,
        [(29.1249, 10.00), (30.20, 10.00), (30.20, 9.00), (30.50, 9.00)],
        pcbnew.F_Cu,
    )
    add_via(board, pewake, (30.50, 9.00))

    # In1 corridor stays left/below the F.Cu high-speed trunks and does not
    # cross any adjacent-layer differential pair.
    add_path(
        board,
        perst,
        [
            (30.50, 12.00),
            (31.00, 12.50),
            (31.00, 24.20),
            (31.65, 24.85),
            (54.00, 24.85),
            (54.00, 27.40),
            (57.90, 27.40),
        ],
        pcbnew.In1_Cu,
    )
    add_path(
        board,
        pewake,
        [
            (30.50, 9.00),
            (31.60, 9.70),
            (31.60, 24.00),
            (32.00, 24.40),
            (56.00, 24.40),
            (56.00, 26.40),
            (59.00, 26.40),
        ],
        pcbnew.In1_Cu,
    )

    # Return to each connector contact's native outer layer before J1.
    add_via(board, perst, (57.90, 27.40))
    add_path(board, perst, [(57.90, 27.40), (58.65, 28.30), (58.65, 32.40)], pcbnew.B_Cu)
    add_via(board, pewake, (59.00, 26.40))
    add_path(board, pewake, [(59.00, 26.40), (58.65, 27.00), (58.65, 32.40)], pcbnew.F_Cu)

    # The two new sideband clearances divide the left edge-pour lobe from its
    # former stitch point. Give that lobe an explicit F/B-to-plane GND stitch.
    add_via(board, gnd, (52.50, 28.50))

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
