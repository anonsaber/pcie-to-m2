#!/usr/bin/env python3
"""Lock the reviewed RT8296A footprint and its local thermal-via implementation."""

from pathlib import Path
import math
import os
import sys


KICAD_ROOT = Path("/Applications/KiCad/KiCad.app/Contents")
KICAD_PYTHON = KICAD_ROOT / "Frameworks/Python.framework/Versions/3.9/bin/python3.9"
KICAD_SITE = KICAD_ROOT / "Frameworks/Python.framework/Versions/3.9/lib/python3.9/site-packages"
if os.environ.get("PCIE_M2_KICAD_PYTHON") != "1":
    if not KICAD_PYTHON.exists():
        raise SystemExit(f"KiCad Python not found: {KICAD_PYTHON}")
    env = dict(os.environ, PCIE_M2_KICAD_PYTHON="1")
    os.execve(str(KICAD_PYTHON), [str(KICAD_PYTHON), *sys.argv], env)
sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402


BOARD = Path("PCIe_to_M2.kicad_pcb")
FOOTPRINT = "Production:RT8296AHZSP_SOP8_EP_Option1_JLC_C259730"


def mm(value):
    return pcbnew.ToMM(value)


def main():
    board_path = Path(sys.argv[1]) if len(sys.argv) > 1 else BOARD
    board = pcbnew.LoadBoard(str(board_path.resolve()))
    findings = []
    u1 = board.FindFootprintByReference("U1")
    if u1 is None:
        raise SystemExit("U1 is missing")
    if u1.GetFPIDAsString() != FOOTPRINT:
        findings.append(f"U1 footprint is {u1.GetFPIDAsString()}, expected {FOOTPRINT}")

    library = pcbnew.FootprintLoad(
        str(Path("libraries/Production.pretty").resolve()),
        "RT8296AHZSP_SOP8_EP_Option1_JLC_C259730",
    )
    if library is None:
        findings.append("Production U1 library footprint cannot be loaded")
    else:
        board_pads = {pad.GetNumber(): pad for pad in u1.Pads()}
        library_pads = {pad.GetNumber(): pad for pad in library.Pads()}
        if set(board_pads) != set(library_pads):
            findings.append("Embedded U1 pad numbers differ from the production library")
        for number in sorted(set(board_pads) & set(library_pads)):
            actual = board_pads[number]
            expected = library_pads[number]
            actual_offset = actual.GetPosition() - u1.GetPosition()
            expected_offset = expected.GetPosition()
            values = (
                mm(actual_offset.x), mm(actual_offset.y),
                mm(actual.GetSize().x), mm(actual.GetSize().y),
            )
            expected_values = (
                mm(expected_offset.x), mm(expected_offset.y),
                mm(expected.GetSize().x), mm(expected.GetSize().y),
            )
            if any(
                not math.isclose(value, expected_value, abs_tol=0.001)
                for value, expected_value in zip(values, expected_values)
            ) or set(actual.GetLayerSet().Seq()) != set(expected.GetLayerSet().Seq()):
                findings.append(f"Embedded U1.{number} geometry differs from production library")

    ep = u1.FindPadByNumber("9")
    if ep is None:
        findings.append("U1 exposed pad 9 is missing")
        thermal_vias = []
    else:
        width, height = mm(ep.GetSize().x), mm(ep.GetSize().y)
        if ep.GetNetname() != "GND":
            findings.append(f"U1.9 net is {ep.GetNetname()}, expected GND")
        if not math.isclose(width, 2.4, abs_tol=0.001) or not math.isclose(
            height, 2.4, abs_tol=0.001
        ):
            findings.append(f"U1.9 land is {width:.3f} x {height:.3f} mm")
        box = ep.GetBoundingBox()
        thermal_vias = []
        for track in board.Tracks():
            if not isinstance(track, pcbnew.PCB_VIA) or track.GetNetname() != "GND":
                continue
            if box.Contains(track.GetPosition()):
                thermal_vias.append(track)
        if len(thermal_vias) != 4:
            findings.append(f"U1.9 contains {len(thermal_vias)} GND thermal vias, expected 4")
        for via in thermal_vias:
            if not math.isclose(mm(via.GetDrillValue()), 0.3, abs_tol=0.001):
                findings.append(f"U1 thermal via drill is {mm(via.GetDrillValue()):.3f} mm")

    print("# RT8296A Footprint / Thermal Audit\n")
    print(f"Board: `{board_path.name}`\n")
    if findings:
        print(f"Result: **FAIL** ({len(findings)} findings)\n")
        for finding in findings:
            print(f"- {finding}")
        raise SystemExit(1)
    print(
        "Result: **PASS**. U1 uses the project-locked RT8296AHZSP/C259730 "
        "SOP-8-EP Option-1 footprint, pad 9 is a 2.4 x 2.4 mm GND land, and four "
        "0.30 mm GND thermal vias sit inside the exposed-pad land. Paste behavior, "
        "assembled solder quality and thermal performance still require JLC preview/"
        "first-article confirmation."
    )


if __name__ == "__main__":
    main()
