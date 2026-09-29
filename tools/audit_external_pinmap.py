#!/usr/bin/env python3
"""Verify the production PCB against the reviewed PCIe/M.2 pin map."""

from pathlib import Path
import math
import os
import re
import sys


def _find_symbol_dir():
    """Resolve the KiCad symbol-library directory for this host.

    The layout differs by OS and KiCad version, so probe for the actual
    marker file rather than assuming a directory shape:
      Debian/Ubuntu KiCad 7+ : /usr/share/kicad/symbols
      Debian/Ubuntu older    : /usr/share/kicad
      macOS bundle           : <Contents>/SharedSupport/symbols
    """
    explicit = os.environ.get("PCIE_M2_KICAD_SYMBOLS")
    if explicit:
        return Path(explicit)
    marker = "Connector.kicad_sym"
    for candidate in ("/usr/share/kicad/symbols", "/usr/share/kicad",
                      "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols"):
        if (Path(candidate) / marker).exists():
            return Path(candidate)
    return Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols")


# macOS bundle root, used only for the optional KiCad-python re-exec below.
KICAD_ROOT = Path(os.environ.get("PCIE_M2_KICAD_ROOT", "/Applications/KiCad/KiCad.app/Contents"))
KICAD_SYMBOLS = _find_symbol_dir()
KICAD_PYTHON = KICAD_ROOT / "Frameworks/Python.framework/Versions/3.9/bin/python3.9"
KICAD_SITE = KICAD_ROOT / "Frameworks/Python.framework/Versions/3.9/lib/python3.9/site-packages"
if os.environ.get("PCIE_M2_KICAD_PYTHON") != "1":
    if not KICAD_PYTHON.exists():
        raise SystemExit(
            "KiCad Python not found. Run this audit on a machine with KiCad installed: "
            f"{KICAD_PYTHON}"
        )
    env = dict(os.environ, PCIE_M2_KICAD_PYTHON="1")
    os.execve(str(KICAD_PYTHON), [str(KICAD_PYTHON), *sys.argv], env)
if KICAD_SITE.exists():
    sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402
from kicad_net_names import find_net, net_of


BOARD = Path("PCIe_to_M2.kicad_pcb")
DESIGN = Path("docs/design/DESIGN.md")
KICAD_CONNECTOR_SYMBOLS = KICAD_SYMBOLS / "Connector.kicad_sym"

# Reviewed against the standard PCIe card-edge assignment and M.2 Socket 3
# pinout cited in docs/REFERENCE_MATRIX.md. Signal names use
# the host/platform perspective (matching CEM and the KiCad Bus_M.2_Socket_M
# symbol): PET is the host transmitter (J1 B-side), PER is the host receiver
# (J1 A-side). J1 A9/A10/B8/B10 are deliberately unconnected: the board is
# 12V-powered and does not use the 3.3V / 3.3Vaux slot rails.
J1_NETS = {
    "A1": "PRSNT#", "A2": "+12V", "A3": "+12V", "A4": "GND",
    "A11": "PERST#",
    "A12": "GND", "A13": "REFCLK_P", "A14": "REFCLK_N", "A15": "GND",
    "A16": "PER0_P", "A17": "PER0_N", "A18": "GND", "A20": "GND",
    "A21": "PER1_P", "A22": "PER1_N", "A23": "GND", "A24": "GND",
    "A25": "PER2_P", "A26": "PER2_N", "A27": "GND", "A28": "GND",
    "A29": "PER3_P", "A30": "PER3_N", "A31": "GND",
    "B1": "+12V", "B2": "+12V", "B3": "+12V", "B4": "GND",
    "B7": "GND",
    "B11": "PEWAKE#", "B13": "GND", "B14": "PET0_P", "B15": "PET0_N",
    "B16": "GND", "B18": "GND", "B19": "PET1_P", "B20": "PET1_N",
    "B21": "GND", "B22": "GND", "B23": "PET2_P", "B24": "PET2_N",
    "B25": "GND", "B26": "GND", "B27": "PET3_P", "B28": "PET3_N",
    "B29": "GND", "B31": "PRSNT#", "B32": "GND",
}

KICAD_J1_NAMES = {
    "A1": "~{PRSNT1}", "A2": "+12V", "A3": "+12V", "A4": "GND",
    "A5": "JTAG2", "A6": "JTAG3", "A7": "JTAG4", "A8": "JTAG5",
    "A9": "+3.3V", "A10": "+3.3V", "A11": "~{PERST}", "A12": "GND",
    "A13": "REFCLK+", "A14": "REFCLK-", "A15": "GND", "A16": "PERp0",
    "A17": "PERn0", "A18": "GND", "A19": "RSVD", "A20": "GND",
    "A21": "PERp1", "A22": "PERn1", "A23": "GND", "A24": "GND",
    "A25": "PERp2", "A26": "PERn2", "A27": "GND", "A28": "GND",
    "A29": "PERp3", "A30": "PERn3", "A31": "GND", "A32": "RSVD",
    "B1": "+12V", "B2": "+12V", "B3": "+12V", "B4": "GND",
    "B5": "SMCLK", "B6": "SMDAT", "B7": "GND", "B8": "+3.3V",
    "B9": "JTAG1", "B10": "3.3Vaux", "B11": "~{WAKE}", "B12": "RSVD",
    "B13": "GND", "B14": "PETp0", "B15": "PETn0", "B16": "GND",
    "B17": "~{PRSNT2}", "B18": "GND", "B19": "PETp1", "B20": "PETn1",
    "B21": "GND", "B22": "GND", "B23": "PETp2", "B24": "PETn2",
    "B25": "GND", "B26": "GND", "B27": "PETp3", "B28": "PETn3",
    "B29": "GND", "B30": "RSVD", "B31": "~{PRSNT2}", "B32": "GND",
}

J2_NETS = {
    "1": "GND", "2": "+3V3", "3": "GND", "4": "+3V3",
    "5": "PER3_N", "7": "PER3_P", "9": "GND", "10": "DAS_DSS#",
    "11": "PET3_N", "12": "+3V3", "13": "PET3_P", "14": "+3V3", "15": "GND",
    "16": "+3V3", "17": "PER2_N", "18": "+3V3", "19": "PER2_P", "21": "GND",
    "23": "PET2_N", "25": "PET2_P", "27": "GND", "29": "PER1_N",
    "31": "PER1_P", "33": "GND", "35": "PET1_N", "37": "PET1_P",
    "39": "GND", "41": "PER0_N", "43": "PER0_P", "45": "GND",
    "47": "PET0_N", "49": "PET0_P", "50": "PERST#", "51": "GND",
    "52": "GND", "53": "REFCLK_N", "54": "PEWAKE#", "55": "REFCLK_P",
    "57": "GND", "69": "PEDET", "70": "+3V3", "71": "GND",
    "72": "+3V3", "73": "GND", "74": "+3V3", "75": "GND",
}

DOCUMENTED_ROWS = (
    "| PCIe 通道 0 主机 TX | B14 / B15 | `PET0_P` / `PET0_N` | 49 / 47 |",
    "| PCIe 通道 0 主机 RX | A16 / A17 | `PER0_P` / `PER0_N` | 43 / 41 |",
    "| PCIe 通道 1 主机 TX | B19 / B20 | `PET1_P` / `PET1_N` | 37 / 35 |",
    "| PCIe 通道 1 主机 RX | A21 / A22 | `PER1_P` / `PER1_N` | 31 / 29 |",
    "| PCIe 通道 2 主机 TX | B23 / B24 | `PET2_P` / `PET2_N` | 25 / 23 |",
    "| PCIe 通道 2 主机 RX | A25 / A26 | `PER2_P` / `PER2_N` | 19 / 17 |",
    "| PCIe 通道 3 主机 TX | B27 / B28 | `PET3_P` / `PET3_N` | 13 / 11 |",
    "| PCIe 通道 3 主机 RX | A29 / A30 | `PER3_P` / `PER3_N` | 7 / 5 |",
    "| 参考时钟 | A13 / A14 | `REFCLK_P` / `REFCLK_N` | 55 / 53 |",
)


def pad_map(footprint):
    return {pad.GetNumber(): pad for pad in footprint.Pads() if pad.GetNumber()}


def check_nets(reference, pads, expected, findings):
    actual_connected = {number: net_of(pad) for number, pad in pads.items() if net_of(pad)}
    if actual_connected != expected:
        for number in sorted(set(actual_connected) | set(expected)):
            if actual_connected.get(number) != expected.get(number):
                findings.append(
                    f"{reference}.{number}: expected {expected.get(number, '<unconnected>')}, "
                    f"found {actual_connected.get(number, '<unconnected>')}"
                )


def main():
    board_path = Path(sys.argv[1]) if len(sys.argv) > 1 else BOARD
    board = pcbnew.LoadBoard(str(board_path.resolve()))
    findings = []
    j1 = board.FindFootprintByReference("J1")
    j2 = board.FindFootprintByReference("J2")
    if j1 is None or j2 is None:
        raise SystemExit("J1 or J2 is missing")

    j1_pads = pad_map(j1)
    j2_pads = pad_map(j2)
    check_nets("J1", j1_pads, J1_NETS, findings)
    check_nets("J2", j2_pads, J2_NETS, findings)

    symbols = KICAD_CONNECTOR_SYMBOLS.read_text(encoding="utf-8")
    start = symbols.find('(symbol "Bus_PCI_Express_x4"')
    end = symbols.find('\n\t(symbol "', start + 10)
    symbol_block = symbols[start:end]
    installed_names = {
        number: name
        for name, number in re.findall(
            r'\(name "([^"]+)"[\s\S]{0,300}?\(number "([AB]\d+)"',
            symbol_block,
        )
    }
    if installed_names != KICAD_J1_NAMES:
        findings.append("Installed KiCad Bus_PCI_Express_x4 pin names differ from the reviewed map")

    if not math.isclose(j1.GetOrientationDegrees(), 0.0, abs_tol=0.001):
        findings.append(f"J1 rotation is {j1.GetOrientationDegrees():.3f} deg")
    for number, pad in j1_pads.items():
        expected_layer = pcbnew.B_Cu if number.startswith("A") else pcbnew.F_Cu
        expected_mask = pcbnew.B_Mask if number.startswith("A") else pcbnew.F_Mask
        layers = set(pad.GetLayerSet().Seq())
        if layers != {expected_layer, expected_mask}:
            findings.append(
                f"J1.{number} layers differ from KiCad PCIe convention: "
                f"{sorted(board.GetLayerName(layer) for layer in layers)}"
            )
        width = pcbnew.ToMM(pad.GetSize().x)
        height = pcbnew.ToMM(pad.GetSize().y)
        expected_height = 3.2 if number in {"A1", "B31"} else 4.3
        if not math.isclose(width, 0.7, abs_tol=0.001) or not math.isclose(
            height, expected_height, abs_tol=0.001
        ):
            findings.append(f"J1.{number} size is {width:.3f} x {height:.3f} mm")

    design_text = DESIGN.read_text(encoding="utf-8")
    for row in DOCUMENTED_ROWS:
        if row not in design_text:
            findings.append(f"DESIGN.md is missing canonical pin-map row: {row}")

    print("# External PCIe/M.2 Pin-Map Audit\n")
    print(f"Board: `{board_path.name}`")
    print(f"Design map: `{DESIGN}`\n")
    if findings:
        print(f"Result: **FAIL** ({len(findings)} findings)\n")
        for finding in findings:
            print(f"- {finding}")
        raise SystemExit(1)
    print(
        "Result: **PASS**. J1/J2 connected pad assignments match the reviewed external "
        "pin map and the installed KiCad Bus_PCI_Express_x4 symbol; J1 A-side pads are "
        "on B.Cu, B-side pads are on F.Cu, active finger sizes match the KiCad PCIe "
        "template convention, and DESIGN.md carries the same nine high-speed mappings."
    )


if __name__ == "__main__":
    main()
