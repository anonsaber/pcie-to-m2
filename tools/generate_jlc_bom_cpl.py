#!/usr/bin/env python3
"""Generate and locally validate the current JLCPCB BOM/CPL files from .eprj3."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eprj3_parser import LAYER_TOP, MIL_TO_MM, get_main_doc, pcb_components

ROOT = Path(__file__).resolve().parents[1]
NATIVE_PCB = ROOT / "PCIe_to_M2_native" / "pcb" / "PCB1.epcb2"
NATIVE_SCH = ROOT / "PCIe_to_M2_native" / "sch" / "Schematic1" / "P1.esch2"
NATIVE_OUT = ROOT / "bom" / "jlc_preview_native"

LEGACY_PCB = ROOT / "unsupport-legacy" / "PCIe_to_M2_readonly_baseline" / "pcb" / "PCIe_to_M2.epcb2"
LEGACY_SCH = ROOT / "unsupport-legacy" / "PCIe_to_M2_readonly_baseline" / "sch" / "PCIe_to_M2" / "PCIe_to_M2.esch2"
LEGACY_OUT = ROOT / "unsupport-legacy" / "bom" / "jlc_preview_current"

PARTS = [
    ("M.2 M-Key socket 4.2mm 67P right-angle", "J2", "Production:UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195", "C601195", "UMAX", "91302-42-067RDM"),
    ("RT8296AHZSP 3A synchronous buck", "U1", "Production:RT8296AHZSP_SOP8_EP_Option1_JLC_C259730", "C259730", "Richtek", "RT8296AHZSP"),
    ("6.8uH 5.0A Irms 7.0A Isat inductor", "L1", "Production:L_CKST0605_7p5x6p6_JLC_C3002649", "C3002649", "CENKER", "CKST0605-6.8uH/M"),
    ("10uF 50V X7R 1206", "CIN1", "Production:PCIE_M2_CIN1@20260916", "C5449000", "CCTC", "TCC1206X7R106K500HT"),
    ("10uF 50V X7R 1206", "CIN2", "Production:PCIE_M2_CIN2@20260916", "C5449000", "CCTC", "TCC1206X7R106K500HT"),
    ("22uF 16V X5R 0805", "COUT1", "Production:PCIE_M2_COUT1@20260916", "C76637", "TDK", "C2012X5R1C226KT000E"),
    ("22uF 16V X5R 0805", "COUT2", "Production:PCIE_M2_COUT2@20260916", "C76637", "TDK", "C2012X5R1C226KT000E"),
    ("22uF 16V X5R 0805", "C1", "Production:PCIE_M2_C1@20260916", "C76637", "TDK", "C2012X5R1C226KT000E"),
    ("22uF 16V X5R 0805", "C2", "Production:PCIE_M2_C2@20260916", "C76637", "TDK", "C2012X5R1C226KT000E"),
    ("100nF 50V X7R 0603", "CBOOT1", "Production:PCIE_M2_CBOOT1@20260916", "C282519", "CCTC", "TCC0603X7R104K500CT"),
    ("100nF 50V X7R 0603", "CSS1", "Production:PCIE_M2_CSS1@20260916", "C282519", "CCTC", "TCC0603X7R104K500CT"),
    ("100nF 50V X7R 0603", "C3", "Production:PCIE_M2_C3@20260916", "C282519", "CCTC", "TCC0603X7R104K500CT"),
    ("100nF 50V X7R 0603", "C4", "Production:PCIE_M2_C4@20260916", "C282519", "CCTC", "TCC0603X7R104K500CT"),
    ("3.3nF 50V X7R 0603", "CCOMP1", "Production:PCIE_M2_CCOMP1@20260916", "C1613", "Samsung Electro-Mechanics", "CL10B332KB8NNNC"),
    ("75k 1% 0603 feedback resistor", "RFB1", "Production:PCIE_M2_RFB1@20260916", "C23242", "UNI-ROYAL", "0603WAF7502T5E"),
    ("24k 1% 0603 feedback resistor", "RFB2", "Production:PCIE_M2_RFB2@20260916", "C23352", "UNI-ROYAL", "0603WAF2402T5E"),
    ("13k 1% 0603 compensation resistor", "RCOMP1", "Production:PCIE_M2_RCOMP1@20260916", "C22797", "UNI-ROYAL", "0603WAF1302T5E"),
    ("100k 1% 0603 enable resistor", "REN1", "Production:PCIE_M2_REN1@20260916", "C25803", "UNI-ROYAL", "0603WAF1003T5E"),
    ("2.2k 0603 activity LED resistor", "RACT1", "Production:PCIE_M2_RACT1@20260916", "C4190", "UNI-ROYAL", "0603WAF2201T5E"),
    ("4.7k 0603 PEDET pull-up", "RPEDET1", "Production:PCIE_M2_RPEDET1@20260916", "C23162", "UNI-ROYAL", "0603WAF4701T5E"),
    ("Green activity LED 0603", "DACT1", "Production:PCIE_M2_DACT1@20260916", "C84267", "NationStar", "NCD0603G1"),
]

NATIVE_FOOTPRINTS = {
    "J2": "CONN-SMD_91302-32-067RDM",
    "U1": "SOP-8_L4.9-W3.9-P1.27-LS6.0-BL-EP2.1",
    "L1": "L_CKST0605_7p5x6p6_Native",
    "CIN1": "C1206",
    "CIN2": "C1206",
    "COUT1": "C0805",
    "COUT2": "C0805",
    "C1": "C0805",
    "C2": "C0805",
    "CBOOT1": "C0603",
    "CSS1": "C0603",
    "C3": "C0603",
    "C4": "C0603",
    "CCOMP1": "C0603",
    "RFB1": "R0603",
    "RFB2": "R0603",
    "RCOMP1": "R0603",
    "REN1": "R0603",
    "RACT1": "R0603",
    "RPEDET1": "R0603",
    "DACT1": "LED0603-RD_1",
}

EXPECTED_PLACEMENT = {
    "J2": {"side": "top", "rotation": "90.000000"},
    "U1": {"side": "top", "rotation": "0.000000"},
    "DACT1": {"side": "top", "rotation": "180.000000"},
}

EXPECTED_PLACEMENT_NATIVE = {
    "J2": {"side": "top", "rotation": "90.000000"},
    "U1": {"side": "top", "rotation": "270.000000"},
    "DACT1": {"side": "top", "rotation": "180.000000"},
}

JLC_CPL_ROTATION_OVERRIDES = {"U1": "270.000000"}
JLC_CPL_ROTATION_OVERRIDES_NATIVE: dict[str, str] = {}


def write_csv(path: Path, header: list[str], rows: list[list[str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract_top_smd_rows(pcb_path: Path) -> list[list[str]]:
    pcb_doc = get_main_doc(pcb_path, "PCB")
    comps = pcb_components(pcb_doc)
    expected_refs = {row[1] for row in PARTS}
    rows: list[list[str]] = []
    for ref in sorted(expected_refs):
        if ref not in comps:
            raise SystemExit(f"Missing assembly component in PCB: {ref}")
        comp = comps[ref]["comp"]
        if comp.get("layerId") != LAYER_TOP:
            raise SystemExit(f"Component {ref} is not on Top layer (layerId={comp.get('layerId')})")
        x_mm = comp["x"] * MIL_TO_MM
        y_mm = comp["y"] * MIL_TO_MM
        rot = float(comp.get("angle") or 0.0) % 360.0
        rows.append([ref, f"{x_mm:.6f}", f"{y_mm:.6f}", "Top", f"{rot:.6f}"])
    return rows


def main(legacy: bool = False) -> None:
    native = not legacy
    pcb_path = LEGACY_PCB if legacy else NATIVE_PCB
    sch_path = LEGACY_SCH if legacy else NATIVE_SCH
    out_dir = LEGACY_OUT if legacy else NATIVE_OUT
    prefix = "PCIe_to_M2_current" if legacy else "PCIe_to_M2_native"
    expected_placement = EXPECTED_PLACEMENT if legacy else EXPECTED_PLACEMENT_NATIVE
    rot_overrides = JLC_CPL_ROTATION_OVERRIDES if legacy else JLC_CPL_ROTATION_OVERRIDES_NATIVE

    out_dir.mkdir(parents=True, exist_ok=True)
    raw_rows = extract_top_smd_rows(pcb_path)

    for ref, expected in expected_placement.items():
        match = next(r for r in raw_rows if r[0] == ref)
        if match[3].lower() != expected["side"] or match[4] != expected["rotation"]:
            raise SystemExit(f"Placement check failed for {ref}: {match} != {expected}")

    bom_header = ["Comment", "Designator", "Footprint", "LCSC Part #", "Manufacturer", "MFR.Part #"]
    bom_rows = [
        [row[0], row[1], NATIVE_FOOTPRINTS[row[1]] if native else row[2], row[3], row[4], row[5]]
        for row in PARTS
    ]
    cpl_header = ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"]
    cpl_rows = [
        [r[0], r[1], r[2], r[3], rot_overrides.get(r[0], r[4])]
        for r in raw_rows
    ]

    bom_path = out_dir / f"{prefix}_jlc_bom_preview.csv"
    cpl_path = out_dir / f"{prefix}_jlc_cpl_preview.csv"
    raw_out = out_dir / f"{prefix}_front_cpl_raw.csv"
    check_path = out_dir / f"{prefix}_local_bom_cpl_check.json"

    write_csv(bom_path, bom_header, bom_rows)
    write_csv(cpl_path, cpl_header, cpl_rows)
    write_csv(raw_out, cpl_header, raw_rows)

    summary = {
        "pcb_sha256": file_sha256(pcb_path),
        "schematic_sha256": file_sha256(sch_path),
        "assembly_refs_count": len(PARTS),
        "unique_lcsc_parts": len({row[3] for row in PARTS}),
        "jlc_cpl_rotation_overrides": rot_overrides,
        "files": {
            bom_path.name: file_sha256(bom_path),
            cpl_path.name: file_sha256(cpl_path),
            raw_out.name: file_sha256(raw_out),
        },
    }
    check_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    label = "legacy" if legacy else "native"
    print(f"Generated JLCPCB BOM/CPL preview ({label}): {len(PARTS)} refs, {summary['unique_lcsc_parts']} C-numbers")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--legacy", action="store_true", help="Generate BOM/CPL snapshot from unmaintained unsupport-legacy/")
    parsed = parser.parse_args()
    main(legacy=parsed.legacy)
