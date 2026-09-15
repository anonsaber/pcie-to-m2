#!/usr/bin/env python3
"""Reorder RT8296A compensation passives for short, non-crossing routes."""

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


def move(board, reference, x_mm, y_mm, rotation_degrees):
    footprint = board.FindFootprintByReference(reference)
    if footprint is None:
        raise RuntimeError(f"Missing footprint: {reference}")
    footprint.SetPosition(
        pcbnew.VECTOR2I(pcbnew.FromMM(x_mm), pcbnew.FromMM(y_mm))
    )
    footprint.SetOrientationDegrees(rotation_degrees)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    for net_name in ("FB", "COMP", "COMP_RC"):
        if any(net_of(track) == net_name for track in board.GetTracks()):
            raise RuntimeError(f"Refusing to move already-routed net: {net_name}")

    # RCOMP1 runs vertically beside U1. CCOMP1 sits immediately above it so
    # their shared COMP_RC pads face one another and need only a short link.
    move(board, "RCOMP1", 12.00, 16.20, 90.0)
    move(board, "CCOMP1", 12.80, 14.60, 90.0)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
