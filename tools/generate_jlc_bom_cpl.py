#!/usr/bin/env python3
"""Generate and locally validate the current JLCPCB BOM/CPL files."""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path


from kicad_runtime import kicad_cli

ROOT = Path(__file__).resolve().parents[1]
PCB = ROOT / "PCIe_to_M2.kicad_pcb"
SCH = ROOT / "PCIe_to_M2.kicad_sch"
OUT = ROOT / "bom" / "jlc_preview_current"
KICAD_CLI = kicad_cli()


PARTS = [
    ("M.2 M-Key socket 4.2mm 67P right-angle", "J2", "Production:UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195", "C601195", "UMAX", "91302-42-067RDM"),
    ("RT8296AHZSP 3A synchronous buck", "U1", "Production:RT8296AHZSP_SOP8_EP_Option1_JLC_C259730", "C259730", "Richtek", "RT8296AHZSP"),
    ("6.8uH 5.0A Irms 7.0A Isat inductor", "L1", "Production:L_CKST0605_7p5x6p6_JLC_C3002649", "C3002649", "CENKER", "CKST0605-6.8uH/M"),
    # 5th-audit round3 item ③: each of the 18 SMD passives now points at its own
    # project lib file Production:PCIE_M2_<REF>@20260916 (board instances migrated
    # in round 5). The 18 rows are split per-ref so the Footprint column and the
    # pcb/sch footprint check are per-reference; identical LCSC parts stay one row
    # per ref (comment/value/LCSC/mfr unchanged, only granularity is finer).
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

EXPECTED_PLACEMENT = {
    "J2": {"side": "top", "rotation": "90.000000"},
    "U1": {"side": "top", "rotation": "0.000000"},
    "DACT1": {"side": "top", "rotation": "180.000000"},
}

# JLC's SMT model is rotated 90 degrees relative to the KiCad footprint model.
# Keep the raw KiCad export above as the design truth; apply this order-preview
# override only to the JLC-facing CPL after the online 1-pin/pad overlay check.
JLC_CPL_ROTATION_OVERRIDES = {"U1": "270.000000"}


def write_csv(path: Path, header: list[str], rows: list[list[str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    if not KICAD_CLI.exists():
        raise SystemExit(f"KiCad CLI not found: {KICAD_CLI}")

    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp_dir:
        raw_path = Path(tmp_dir) / "front-all.csv"
        sch_bom_path = Path(tmp_dir) / "schematic-bom.csv"
        subprocess.run(
            [
                str(KICAD_CLI), "pcb", "export", "pos", "--format", "csv",
                "--units", "mm", "--side", "front", "--exclude-dnp",
                "-o", str(raw_path), str(PCB),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        with raw_path.open(newline="", encoding="utf-8-sig") as stream:
            exported = {row["Ref"]: row for row in csv.DictReader(stream)}
        subprocess.run(
            [
                str(KICAD_CLI), "sch", "export", "bom", "--exclude-dnp",
                "--fields", "Reference,Value,Footprint,JLCPCB,DNP",
                "--labels", "Reference,Value,Footprint,LCSC Part #,DNP",
                "--sort-field", "Reference", "-o", str(sch_bom_path), str(SCH),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        with sch_bom_path.open(newline="", encoding="utf-8-sig") as stream:
            schematic = {row["Reference"]: row for row in csv.DictReader(stream)}

    assembly_refs = []
    for part in PARTS:
        assembly_refs.extend(ref.strip() for ref in part[1].split(","))
    assembly_refs = sorted(assembly_refs)

    missing = sorted(set(assembly_refs) - set(exported))
    if missing:
        raise SystemExit(f"BOM references missing from current PCB position export: {missing}")

    expected_lcsc = {}
    for part in PARTS:
        for ref in part[1].split(","):
            expected_lcsc[ref.strip()] = part[3]
    schematic_missing = sorted(set(assembly_refs) - set(schematic))
    schematic_lcsc_mismatch = {
        ref: {"schematic": schematic.get(ref, {}).get("LCSC Part #", ""), "bom": expected_lcsc[ref]}
        for ref in assembly_refs
        if schematic.get(ref, {}).get("LCSC Part #", "") != expected_lcsc[ref]
    }
    if schematic_missing or schematic_lcsc_mismatch:
        raise SystemExit(
            "Schematic/BOM mismatch: "
            f"missing={schematic_missing}, lcsc={schematic_lcsc_mismatch}"
        )

    expected_footprints = {}
    for part in PARTS:
        for ref in part[1].split(","):
            expected_footprints[ref.strip()] = part[2]
    pcb_footprint_mismatch = {
        ref: {
            "pcb": exported[ref]["Package"],
            "bom": expected_footprints[ref].split(":")[-1],
        }
        for ref in assembly_refs
        if exported[ref]["Package"] != expected_footprints[ref].split(":")[-1]
    }
    schematic_footprint_mismatch = {
        ref: {
            "schematic": schematic[ref]["Footprint"],
            "bom": expected_footprints[ref],
        }
        for ref in assembly_refs
        if schematic[ref]["Footprint"] != expected_footprints[ref]
    }
    schematic_pcb_value_mismatch = {
        ref: {
            "schematic": schematic[ref]["Value"],
            "pcb": exported[ref]["Val"],
        }
        for ref in assembly_refs
        if schematic[ref]["Value"] != exported[ref]["Val"]
    }
    if pcb_footprint_mismatch or schematic_footprint_mismatch or schematic_pcb_value_mismatch:
        raise SystemExit(
            "Schematic/PCB/BOM identity mismatch: "
            f"pcb_footprints={pcb_footprint_mismatch}, "
            f"schematic_footprints={schematic_footprint_mismatch}, "
            f"values={schematic_pcb_value_mismatch}"
        )

    bom_path = OUT / "PCIe_to_M2_current_jlc_bom_preview.csv"
    bom_header = ["Comment", "Designator", "Footprint", "LCSC Part #", "Manufacturer", "MFR.Part #"]
    write_csv(bom_path, bom_header, [list(part) for part in PARTS])

    raw_rows = []
    cpl_rows = []
    side_mismatch = {}
    placement_mismatch = {}
    for ref in assembly_refs:
        row = exported[ref]
        if row["Side"] != "top":
            side_mismatch[ref] = row["Side"]
        if ref in EXPECTED_PLACEMENT:
            expected = EXPECTED_PLACEMENT[ref]
            if row["Side"] != expected["side"] or row["Rot"] != expected["rotation"]:
                placement_mismatch[ref] = {
                    "actual": {"side": row["Side"], "rotation": row["Rot"]},
                    "expected": expected,
                }
        raw_rows.append([row[key] for key in ["Ref", "Val", "Package", "PosX", "PosY", "Rot", "Side"]])
        cpl_rows.append(
            [ref, row["PosX"], row["PosY"], "Top", JLC_CPL_ROTATION_OVERRIDES.get(ref, row["Rot"])]
        )

    raw_out = OUT / "PCIe_to_M2_current_front_cpl_raw.csv"
    write_csv(raw_out, ["Ref", "Val", "Package", "PosX", "PosY", "Rot", "Side"], raw_rows)

    cpl_path = OUT / "PCIe_to_M2_current_jlc_cpl_preview.csv"
    write_csv(cpl_path, ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"], cpl_rows)

    j2 = exported["J2"]
    checks = {
        "pcb": str(PCB.relative_to(ROOT)),
        "pcb_sha256": file_sha256(PCB),
        "schematic_sha256": file_sha256(SCH),
        "bom_refs": assembly_refs,
        "cpl_refs": [row[0] for row in cpl_rows],
        "missing_from_cpl": sorted(set(assembly_refs) - {row[0] for row in cpl_rows}),
        "extra_in_cpl_not_bom": sorted({row[0] for row in cpl_rows} - set(assembly_refs)),
        "excluded_non_assembly_refs": sorted(set(exported) - set(assembly_refs)),
        "all_lcsc_numbers_present": all(part[3].startswith("C") for part in PARTS),
        "schematic_missing_assembly_refs": schematic_missing,
        "schematic_lcsc_mismatch": schematic_lcsc_mismatch,
        "pcb_footprint_mismatch": pcb_footprint_mismatch,
        "schematic_footprint_mismatch": schematic_footprint_mismatch,
        "schematic_pcb_value_mismatch": schematic_pcb_value_mismatch,
        "side_mismatch": side_mismatch,
        "placement_mismatch": placement_mismatch,
        "schematic_non_assembly_refs": sorted(set(schematic) - set(assembly_refs)),
        "j2": {
            "lcsc": "C601195",
            "position_mm": {"x": j2["PosX"], "y": j2["PosY"]},
            "layer": "Top",
            "rotation_deg": j2["Rot"],
            "expected_local_state": {"layer": "Top", "rotation_deg": "90.000000"},
            "local_state_matches": j2["Side"] == "top" and j2["Rot"] == "90.000000",
            "remaining_external_check": "Confirm the server-side JLC domestic assembly preview and physical front-side card insertion direction.",
        },
        "coordinate_note": "CPL keeps KiCad CSV PosY (negative board-file Y), following the JLC KiCad column-renaming workflow.",
        "jlc_cpl_rotation_overrides": JLC_CPL_ROTATION_OVERRIDES,
        "files": {
            bom_path.name: file_sha256(bom_path),
            cpl_path.name: file_sha256(cpl_path),
            raw_out.name: file_sha256(raw_out),
        },
        "local_result": "PASS",
    }
    if (
        checks["missing_from_cpl"]
        or checks["extra_in_cpl_not_bom"]
        or checks["schematic_missing_assembly_refs"]
        or checks["schematic_lcsc_mismatch"]
        or checks["pcb_footprint_mismatch"]
        or checks["schematic_footprint_mismatch"]
        or checks["schematic_pcb_value_mismatch"]
        or checks["side_mismatch"]
        or checks["placement_mismatch"]
        or not checks["all_lcsc_numbers_present"]
        or not checks["j2"]["local_state_matches"]
    ):
        checks["local_result"] = "FAIL"

    report = OUT / "PCIe_to_M2_current_local_bom_cpl_check.json"
    report.write_text(json.dumps(checks, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    if checks["local_result"] != "PASS":
        raise SystemExit(f"Local BOM/CPL validation failed; inspect {report}")

    print(f"PASS: {len(assembly_refs)} assembly references, J2 Top/90deg/C601195")
    print(report)


if __name__ == "__main__":
    main()
