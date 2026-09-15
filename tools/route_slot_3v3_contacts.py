#!/usr/bin/env python3
"""DISABLED (2026-09-14): the PCIe-slot 3.3 V contacts are intentionally NC.

Earlier revisions bridged the unused PCIe-slot 3.3 V contacts (J1 A9/A10/B8/B10)
onto a local ``PCIE_3V3_SLOT`` island.  The board is 12 V powered and does not
use the slot 3.3 V / 3.3Vaux rails, so those four edge pads were changed to
no-connect in the schematic and have no net in the PCB.  The ``PCIE_3V3_SLOT``
net no longer exists, so this generator is kept only as a historical record and
refuses to run.
"""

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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    net = find_net(board, "PCIE_3V3_SLOT")
    if net is None:
        raise SystemExit(
            "PCIE_3V3_SLOT no longer exists: J1 A9/A10/B8/B10 are intentionally "
            "no-connect as of 2026-09-14. This generator is disabled; see "
            "docs/design/DESIGN.md section 5.4."
        )
    raise SystemExit(
        "Unexpected PCIE_3V3_SLOT net present. Reconcile with the 2026-09-14 "
        "3V3/3V3aux split before routing."
    )


if __name__ == "__main__":
    main()
