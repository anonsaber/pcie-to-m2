#!/usr/bin/env python3
"""Verify that connected schematic pins match the PCB pad net assignments."""

from pathlib import Path
import argparse
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET


KICAD_ROOT = Path("/Applications/KiCad/KiCad.app/Contents")
KICAD_CLI = KICAD_ROOT / "MacOS" / "kicad-cli"
KICAD_PYTHON = (
    KICAD_ROOT / "Frameworks/Python.framework/Versions/3.9/bin/python3.9"
)
KICAD_SITE = (
    KICAD_ROOT
    / "Frameworks/Python.framework/Versions/3.9/lib/python3.9/site-packages"
)
if os.environ.get("PCIE_M2_KICAD_PYTHON") != "1":
    if not KICAD_PYTHON.exists():
        raise SystemExit(
            "KiCad Python not found. Run this audit on a machine with KiCad installed: "
            f"{KICAD_PYTHON}"
        )
    env = dict(os.environ, PCIE_M2_KICAD_PYTHON="1")
    os.execve(str(KICAD_PYTHON), [str(KICAD_PYTHON), *sys.argv], env)
sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402


# H3/H4/H5 are mechanical hardware. J2 pads 76/77 are grounded shell tabs that are
# present in the production footprint but not in the 67-pin schematic symbol.
ALLOWED_PCB_ONLY = {("J2", "76"), ("J2", "77")}
ALLOWED_PCB_ONLY_REFS = {"H3", "H4", "H5"}


def normalize_net(name):
    return name.lstrip("/")


def schematic_nodes(path):
    with tempfile.TemporaryDirectory() as temp_dir:
        netlist = Path(temp_dir) / "schematic.xml"
        subprocess.run(
            [
                str(KICAD_CLI),
                "sch",
                "export",
                "netlist",
                "--format",
                "kicadxml",
                "-o",
                str(netlist),
                str(path.resolve()),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        root = ET.parse(netlist).getroot()

    nodes = {}
    for net in root.find("nets"):
        name = normalize_net(net.attrib["name"])
        if name.startswith("unconnected-("):
            continue
        for node in net.findall("node"):
            nodes[(node.attrib["ref"], node.attrib["pin"])] = name
    return nodes


def pcb_nodes(path):
    board = pcbnew.LoadBoard(str(path.resolve()))
    nodes = {}
    for footprint in board.GetFootprints():
        reference = footprint.GetReference()
        for pad in footprint.Pads():
            number = pad.GetNumber()
            if number:
                nodes[(reference, number)] = normalize_net(pad.GetNetname())
    return nodes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("schematic", nargs="?", type=Path, default=Path("PCIe_to_M2.kicad_sch"))
    parser.add_argument("pcb", nargs="?", type=Path, default=Path("PCIe_to_M2.kicad_pcb"))
    args = parser.parse_args()

    if not KICAD_CLI.exists():
        raise SystemExit(f"KiCad CLI not found: {KICAD_CLI}")

    schematic = schematic_nodes(args.schematic)
    pcb = pcb_nodes(args.pcb)
    missing = []
    mismatched = []
    unexpected = []

    for key, expected in sorted(schematic.items()):
        if key not in pcb:
            missing.append((key, expected))
        elif pcb[key] != expected:
            mismatched.append((key, expected, pcb[key]))

    for key, actual in sorted(pcb.items()):
        if not actual or key in schematic:
            continue
        if key in ALLOWED_PCB_ONLY or key[0] in ALLOWED_PCB_ONLY_REFS:
            continue
        unexpected.append((key, actual))

    if missing or mismatched or unexpected:
        print("schematic-pcb-parity: FAIL")
        for key, expected in missing:
            print(f"  missing PCB pad: {key[0]}.{key[1]} expected={expected}")
        for key, expected, actual in mismatched:
            print(
                f"  net mismatch: {key[0]}.{key[1]} "
                f"schematic={expected} pcb={actual}"
            )
        for key, actual in unexpected:
            print(f"  unexpected connected PCB pad: {key[0]}.{key[1]} net={actual}")
        raise SystemExit(1)

    print(
        "schematic-pcb-parity: PASS; "
        f"connected schematic pins={len(schematic)}; net mismatches=0; "
        "allowed PCB-only items=H3,H4,H5,J2.76,J2.77"
    )


if __name__ == "__main__":
    main()
