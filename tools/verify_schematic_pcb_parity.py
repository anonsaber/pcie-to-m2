#!/usr/bin/env python3
"""Verify schematic components, all pins, and connected nets against the PCB."""

from pathlib import Path
import argparse
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET


KICAD_ROOT = Path("/Applications/KiCad/KiCad.app/Contents")
# Allow overriding kicad-cli on non-macOS hosts (mirrors the
# PCIE_M2_KICAD_PYTHON escape hatch below; default is unchanged).
KICAD_CLI = Path(
    os.environ.get("PCIE_M2_KICAD_CLI", str(KICAD_ROOT / "MacOS" / "kicad-cli"))
)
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


# H3/H4/H5 are PCB-only mechanical hardware. J2 shell/mounting pads are
# intentionally unnumbered and therefore do not masquerade as electrical pins.
ALLOWED_PCB_ONLY = set()
ALLOWED_PCB_ONLY_REFS = {"H3", "H4", "H5"}
EXPECTED_J2_PINS = {str(number) for number in range(1, 59)} | {
    str(number) for number in range(67, 76)
}


def normalize_net(name):
    return name.lstrip("/")


def schematic_data(path):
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

    components = {}
    for component in root.find("components"):
        reference = component.attrib["ref"]
        components[reference] = {
            "footprint": (component.findtext("footprint") or "").strip(),
            "pins": {
                pin.attrib["num"]
                for pin in component.findall("./units/unit/pins/pin")
            },
        }

    nodes = {}
    for net in root.find("nets"):
        name = normalize_net(net.attrib["name"])
        if name.startswith("unconnected-("):
            continue
        for node in net.findall("node"):
            nodes[(node.attrib["ref"], node.attrib["pin"])] = name
    return components, nodes


def pcb_data(path):
    board = pcbnew.LoadBoard(str(path.resolve()))
    nodes = {}
    components = {}
    for footprint in board.GetFootprints():
        reference = footprint.GetReference()
        components[reference] = {
            "pins": set(),
        }
        for pad in footprint.Pads():
            number = pad.GetNumber()
            if number:
                components[reference]["pins"].add(number)
                nodes[(reference, number)] = normalize_net(pad.GetNetname())
    return components, nodes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("schematic", nargs="?", type=Path, default=Path("PCIe_to_M2.kicad_sch"))
    parser.add_argument("pcb", nargs="?", type=Path, default=Path("PCIe_to_M2.kicad_pcb"))
    args = parser.parse_args()

    if not KICAD_CLI.exists():
        raise SystemExit(f"KiCad CLI not found: {KICAD_CLI}")

    schematic_components, schematic = schematic_data(args.schematic)
    pcb_components, pcb = pcb_data(args.pcb)
    missing_footprints = []
    missing_components = []
    missing_pads = []
    extra_pads = []
    j2_errors = []
    missing = []
    mismatched = []
    unexpected = []

    for reference, component in sorted(schematic_components.items()):
        if not component["footprint"]:
            missing_footprints.append(reference)
        if reference not in pcb_components:
            missing_components.append(reference)
            continue
        pcb_pins = pcb_components[reference]["pins"]
        for pin in sorted(component["pins"] - pcb_pins):
            missing_pads.append((reference, pin))
        for pin in sorted(pcb_pins - component["pins"]):
            if (reference, pin) not in ALLOWED_PCB_ONLY:
                extra_pads.append((reference, pin))

    j2_schematic = schematic_components.get("J2", {}).get("pins", set())
    j2_pcb = pcb_components.get("J2", {}).get("pins", set())
    if j2_schematic != EXPECTED_J2_PINS:
        j2_errors.append(("schematic", j2_schematic))
    if j2_pcb != EXPECTED_J2_PINS:
        j2_errors.append(("PCB", j2_pcb))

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

    if (
        missing_footprints
        or missing_components
        or missing_pads
        or extra_pads
        or j2_errors
        or missing
        or mismatched
        or unexpected
    ):
        print("schematic-pcb-parity: FAIL")
        for reference in missing_footprints:
            print(f"  missing schematic Footprint property: {reference}")
        for reference in missing_components:
            print(f"  missing PCB component: {reference}")
        for reference, pin in missing_pads:
            print(f"  schematic pin has no numbered PCB pad: {reference}.{pin}")
        for reference, pin in extra_pads:
            print(f"  numbered PCB pad has no schematic pin: {reference}.{pin}")
        for source, pins in j2_errors:
            missing_key = sorted(EXPECTED_J2_PINS - pins, key=int)
            forbidden_key = sorted(pins - EXPECTED_J2_PINS, key=int)
            print(
                f"  J2 {source} is not the 67-contact M-key set: "
                f"missing={missing_key} unexpected={forbidden_key}"
            )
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
        f"components={len(schematic_components)}; "
        f"all schematic pins={sum(len(item['pins']) for item in schematic_components.values())}; "
        f"connected schematic pins={len(schematic)}; net mismatches=0; "
        "J2 M-key contacts=67 (1-58,67-75); "
        "allowed PCB-only items=H3,H4,H5 and unnumbered J2 mounting pads"
    )


if __name__ == "__main__":
    main()
