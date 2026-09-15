#!/usr/bin/env python3
"""Move the PEDET pull-up beside J2 and route both short connections."""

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


def add_track(board, net, start, end, width_mm=0.20):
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
    rail = find_net(board, "+3V3")
    pedet = find_net(board, "PEDET")
    if rail is None or pedet is None:
        raise RuntimeError("Missing +3V3 or PEDET net")

    resistor = next(fp for fp in board.GetFootprints() if fp.GetReference() == "RPEDET1")
    resistor.SetPosition(point(18.50, 6.25))
    resistor.SetOrientationDegrees(0)

    add_track(board, rail, (14.20, 6.80), (17.70, 6.25), 0.25)
    add_track(board, pedet, (19.30, 6.25), (21.5751, 6.25))

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
