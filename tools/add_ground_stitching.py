#!/usr/bin/env python3
"""Add first-pass GND return vias around PCIe layer transitions."""

from pathlib import Path
import argparse
import sys

KICAD_SITE = Path(
    "/Applications/KiCad/KiCad.app/Contents/Frameworks/"
    "Python.framework/Versions/3.9/lib/python3.9/site-packages"
)
sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402


STITCH_POINTS_MM = (
    # J2-side paired transitions.
    (17.50, 10.75),
    # TX/REFCLK reorder transitions.
    (31.40, 6.70),
    (35.50, 11.80),
    (39.50, 14.80),
    (43.50, 17.80),
    # J1-side transition corridor. These sit outside the paired signal vias.
    (61.30, 29.10),
    (67.80, 31.50),
    (80.20, 29.70),
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    gnd = board.FindNet("GND")
    if gnd is None:
        raise RuntimeError("Missing GND net")

    for x_mm, y_mm in STITCH_POINTS_MM:
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(
            pcbnew.VECTOR2I(pcbnew.FromMM(x_mm), pcbnew.FromMM(y_mm))
        )
        via.SetWidth(pcbnew.FromMM(0.60))
        via.SetDrill(pcbnew.FromMM(0.30))
        via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        via.SetNet(gnd)
        board.Add(via)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
