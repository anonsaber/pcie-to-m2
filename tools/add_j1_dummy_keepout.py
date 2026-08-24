#!/usr/bin/env python3
"""Add the all-copper keepout that defines the J1 mechanical dummy tongue."""

from pathlib import Path
import os
import sys

KICAD_ROOT = Path("/Applications/KiCad/KiCad.app/Contents")
KICAD_PYTHON = KICAD_ROOT / "Frameworks/Python.framework/Versions/3.9/bin/python3.9"
KICAD_SITE = KICAD_ROOT / "Frameworks/Python.framework/Versions/3.9/lib/python3.9/site-packages"
if os.environ.get("PCIE_M2_KICAD_PYTHON") != "1":
    if not KICAD_PYTHON.exists():
        raise SystemExit(
            "KiCad Python not found. Run this tool on a machine with KiCad installed: "
            f"{KICAD_PYTHON}"
        )
    env = dict(os.environ, PCIE_M2_KICAD_PYTHON="1")
    os.execve(str(KICAD_PYTHON), [str(KICAD_PYTHON), *sys.argv], env)
sys.path.insert(0, str(KICAD_SITE))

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
