#!/usr/bin/env python3
"""Add the all-copper keepout that defines the J1 mechanical dummy tongue."""

from pathlib import Path
import sys

from kicad_runtime import ensure_pcbnew

ensure_pcbnew()

import pcbnew  # noqa: E402


BOARD = Path("PCIe_to_M2.kicad_pcb")
ZONE_NAME = "J1_DUMMY_ALL_COPPER_KEEPOUT"

# This rectangle encloses the complete x8-only mechanical tongue. Its small
# extension past Edge.Cuts makes the clearance unambiguous after CAM clipping.
POLYGON_MM = ((84.10, 25.90), (99.35, 25.90), (99.35, 38.10), (84.10, 38.10))


def main():
    board_path = Path(sys.argv[1]) if len(sys.argv) > 1 else BOARD
    board = pcbnew.LoadBoard(str(board_path.resolve()))

    for zone in list(board.Zones()):
        if zone.GetZoneName() == ZONE_NAME:
            board.Remove(zone)

    keepout = pcbnew.ZONE(board)
    keepout.SetZoneName(ZONE_NAME)
    keepout.SetIsRuleArea(True)
    keepout.SetLayerSet(pcbnew.LSET.AllCuMask())
    keepout.SetDoNotAllowPads(True)
    keepout.SetDoNotAllowTracks(True)
    keepout.SetDoNotAllowVias(True)
    keepout.SetDoNotAllowZoneFills(True)

    outline = keepout.Outline()
    outline.NewOutline()
    for x_mm, y_mm in POLYGON_MM:
        outline.Append(pcbnew.FromMM(x_mm), pcbnew.FromMM(y_mm))

    board.Add(keepout)
    pcbnew.SaveBoard(str(board_path.resolve()), board)
    print(f"Updated {board_path}: {ZONE_NAME} on all copper layers")


if __name__ == "__main__":
    main()
