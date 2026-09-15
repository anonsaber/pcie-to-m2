#!/usr/bin/env python3
"""Reset the board to the normalized, intentionally unrouted production baseline.

WARNING: this removes every track, via, and copper zone. Do not run after final routing.
"""

from pathlib import Path
import math
import sys

KICAD_SITE = Path(
    "/Applications/KiCad/KiCad.app/Contents/Frameworks/"
    "Python.framework/Versions/3.9/lib/python3.9/site-packages"
)
sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402
from kicad_net_names import find_net, net_of


ROOT = Path(__file__).resolve().parents[1]
BOARD_PATH = ROOT / "PCIe_to_M2.kicad_pcb"
PRODUCTION_LIB = ROOT / "libraries" / "Production.pretty"


def net(board, name):
    item = find_net(board, name)
    if item is None:
        raise RuntimeError(f"Missing board net: {name}")
    return item


def replace_footprint(board, reference, library_name, fpid, value=None):
    old = board.FindFootprintByReference(reference)
    if old is None:
        raise RuntimeError(f"Missing footprint: {reference}")

    pad_nets = {pad.GetNumber(): pad.GetNet() for pad in old.Pads()}
    replacement = pcbnew.FootprintLoad(str(PRODUCTION_LIB), library_name)
    if replacement is None:
        raise RuntimeError(f"Cannot load production footprint: {library_name}")

    replacement.SetReference(reference)
    replacement.SetValue(value if value is not None else old.GetValue())
    replacement.SetPosition(old.GetPosition())
    replacement.SetOrientation(old.GetOrientation())
    replacement.SetLayer(old.GetLayer())
    replacement.SetFPIDAsString(fpid)

    for pad in replacement.Pads():
        if pad.GetNumber() in pad_nets:
            pad.SetNet(pad_nets[pad.GetNumber()])

    board.Remove(old)
    board.Add(replacement)
    return board.FindFootprintByReference(reference)


def main():
    board = pcbnew.LoadBoard(str(BOARD_PATH))

    j1 = board.FindFootprintByReference("J1")
    j1.SetFPIDAsString("Production:PCIe_x8_mech_x4_active_edge_candidate")
    j1.SetValue("PCIe_x8_mech_x4_active_edge")

    j1_nets = {
        "A1": "PRSNT#",
        "A2": "+12V", "A3": "+12V", "A4": "GND",
        # A9/A10/B8/B10 (3.3V / 3.3Vaux slot rails) are intentionally left
        # unconnected: this board is 12V-powered and does not use those rails.
        "A11": "PERST#", "A12": "GND",
        "A13": "REFCLK_P", "A14": "REFCLK_N", "A15": "GND",
        "A16": "PER0_P", "A17": "PER0_N", "A18": "GND", "A20": "GND",
        "A21": "PER1_P", "A22": "PER1_N", "A23": "GND", "A24": "GND",
        "A25": "PER2_P", "A26": "PER2_N", "A27": "GND", "A28": "GND",
        "A29": "PER3_P", "A30": "PER3_N", "A31": "GND",
        "B1": "+12V", "B2": "+12V", "B3": "+12V", "B4": "GND",
        "B7": "GND",
        "B11": "PEWAKE#", "B13": "GND",
        "B14": "PET0_P", "B15": "PET0_N", "B16": "GND", "B18": "GND",
        "B19": "PET1_P", "B20": "PET1_N", "B21": "GND", "B22": "GND",
        "B23": "PET2_P", "B24": "PET2_N", "B25": "GND", "B26": "GND",
        "B27": "PET3_P", "B28": "PET3_N", "B29": "GND",
        "B31": "PRSNT#", "B32": "GND",
    }
    for pad in j1.Pads():
        layers = pcbnew.LSET()
        if pad.GetNumber().startswith("A"):
            layers.AddLayer(pcbnew.B_Cu)
            layers.AddLayer(pcbnew.B_Mask)
        else:
            layers.AddLayer(pcbnew.F_Cu)
            layers.AddLayer(pcbnew.F_Mask)
        pad.SetLayerSet(layers)
        name = j1_nets.get(pad.GetNumber())
        if name:
            pad.SetNet(net(board, name))
        else:
            pad.SetNetCode(0)

    for reference in ("C1", "C2"):
        fp = board.FindFootprintByReference(reference)
        fp.SetFPIDAsString("Capacitor_SMD:C_0805_2012Metric")
        fp.SetValue("22uF 16V")
        theta = math.radians(fp.GetOrientationDegrees())
        center = fp.GetPosition()
        for pad in fp.Pads():
            local_x = -0.95 if pad.GetNumber() == "1" else 0.95
            dx = local_x * math.cos(theta)
            dy = local_x * math.sin(theta)
            pad.SetPosition(
                pcbnew.VECTOR2I(
                    center.x + pcbnew.FromMM(dx),
                    center.y + pcbnew.FromMM(dy),
                )
            )
            pad.SetSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.0), pcbnew.FromMM(1.25)))
    for reference in ("C3", "C4"):
        fp = board.FindFootprintByReference(reference)
        fp.SetValue("100nF 50V")

    board.FindFootprintByReference("DACT1").SetValue("GREEN_C84267")

    # M.2 pin 52 is strapped low so a standard CEM slot's always-available
    # reference clock is requested without a CLKREQ# pin on the edge connector.
    j2 = board.FindFootprintByReference("J2")
    for pad in j2.Pads():
        if pad.GetNumber() == "52":
            pad.SetNet(net(board, "GND"))

    # The inherited generated routes do not satisfy pair topology, layer-reference,
    # width, or skew requirements. Remove them only after all footprint edits because
    # KiCad's SWIG bindings invalidate some lookup objects during bulk track removal.
    tracks = list(board.GetTracks())
    zones = list(board.Zones())
    for track in tracks:
        board.Remove(track)
    for zone in zones:
        board.Remove(zone)

    board.BuildListOfNets()
    pcbnew.SaveBoard(str(BOARD_PATH), board)


if __name__ == "__main__":
    main()
