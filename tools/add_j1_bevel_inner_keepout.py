#!/usr/bin/env python3
"""Add the inner-layer copper keepout required by the J1 edge bevel."""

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
ZONE_NAME = "J1_BEVEL_INNER_COPPER_KEEPOUT"

# PCIe CEM Figure 5-3 defines a 1.30 +/- 0.25 mm bevel depth. The
# 1.60 mm band covers the 1.55 mm maximum plus 0.05 mm design margin.
# It spans the complete x8 mechanical insertion edge, including the x4-active
# fingers, key gaps and x8-only dummy tongue. Its small extension past
# Edge.Cuts makes the CAM intent unambiguous after clipping.
POLYGON_MM = ((47.90, 36.40), (99.35, 36.40), (99.35, 38.10), (47.90, 38.10))


def main():
    board_path = Path(sys.argv[1]) if len(sys.argv) > 1 else BOARD
    board = pcbnew.LoadBoard(str(board_path.resolve()))

    existing = [zone for zone in board.Zones() if zone.GetZoneName() == ZONE_NAME]
    keepout = existing[0] if existing else pcbnew.ZONE(board)
    for duplicate in existing[1:]:
        board.Remove(duplicate)

    keepout.SetZoneName(ZONE_NAME)
    keepout.SetIsRuleArea(True)
    inner_layers = pcbnew.LSET()
    inner_layers.AddLayer(pcbnew.In1_Cu)
    inner_layers.AddLayer(pcbnew.In2_Cu)
    keepout.SetLayerSet(inner_layers)
    keepout.SetDoNotAllowPads(True)
    keepout.SetDoNotAllowTracks(True)
    keepout.SetDoNotAllowVias(True)
    keepout.SetDoNotAllowZoneFills(True)

    outline = keepout.Outline()
    outline.RemoveAllContours()
    outline.NewOutline()
    for x_mm, y_mm in POLYGON_MM:
        outline.Append(pcbnew.FromMM(x_mm), pcbnew.FromMM(y_mm))

    if not existing:
        board.Add(keepout)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(board_path.resolve()), board)
    print(f"Updated {board_path}: {ZONE_NAME} on In1.Cu and In2.Cu")


if __name__ == "__main__":
    main()
