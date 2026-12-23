#!/usr/bin/env python3
"""Gate 15 (R7-②): BOM/CPL preview snapshot drift self-check against .eprj3."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_jlc_bom_cpl import JLC_CPL_ROTATION_OVERRIDES, extract_top_smd_rows

ROOT = Path(__file__).resolve().parent.parent
PCB = ROOT / "PCIe_to_M2_readonly_baseline" / "pcb" / "PCIe_to_M2.epcb2"
SCH = ROOT / "PCIe_to_M2_readonly_baseline" / "sch" / "PCIe_to_M2" / "PCIe_to_M2.esch2"
SAVED_CPL = ROOT / "bom" / "jlc_preview_current" / "PCIe_to_M2_current_jlc_cpl_preview.csv"
SNAPSHOT_JSON = ROOT / "bom" / "jlc_preview_current" / "PCIe_to_M2_current_local_bom_cpl_check.json"
CPL_DRIFT_REFS = ("CSS1", "U1", "L1", "J2", "CIN1", "CBOOT1", "CCOMP1", "RCOMP1")
SNAPSHOT_FILE_MAP = {
    "PCIe_to_M2_current_jlc_bom_preview.csv": ROOT / "bom" / "jlc_preview_current" / "PCIe_to_M2_current_jlc_bom_preview.csv",
    "PCIe_to_M2_current_jlc_cpl_preview.csv": ROOT / "bom" / "jlc_preview_current" / "PCIe_to_M2_current_jlc_cpl_preview.csv",
    "PCIe_to_M2_current_front_cpl_raw.csv": ROOT / "bom" / "jlc_preview_current" / "PCIe_to_M2_current_front_cpl_raw.csv",
}


def main() -> int:
    findings: list[str] = []
    if not SNAPSHOT_JSON.exists() or not SAVED_CPL.exists():
        print("FAIL: missing tracked BOM/CPL preview snapshot")
        return 1

    snap = json.loads(SNAPSHOT_JSON.read_text(encoding="utf-8"))
    for field, fpath in (("pcb_sha256", PCB), ("schematic_sha256", SCH)):
        expected = snap.get(field)
        actual = hashlib.sha256(fpath.read_bytes()).hexdigest()
        if expected != actual:
            findings.append(f"{fpath.name}: snapshot {str(expected)[:12]} != actual {actual[:12]}")

    for name, fpath in SNAPSHOT_FILE_MAP.items():
        expected = snap.get("files", {}).get(name)
        actual = hashlib.sha256(fpath.read_bytes()).hexdigest()
        if expected != actual:
            findings.append(f"{name}: snapshot {str(expected)[:12]} != actual {actual[:12]}")

    live_rows = {
        r[0]: (r[1], r[2], r[3], JLC_CPL_ROTATION_OVERRIDES.get(r[0], r[4]))
        for r in extract_top_smd_rows(PCB)
    }
    with SAVED_CPL.open(encoding="utf-8") as fh:
        saved_rows = {
            row["Designator"]: (row["Mid X"], row["Mid Y"], row["Layer"], row["Rotation"])
            for row in csv.DictReader(fh)
        }

    for ref in sorted(live_rows):
        if live_rows.get(ref) != saved_rows.get(ref):
            findings.append(f"CPL drift on {ref}: live={live_rows.get(ref)} saved={saved_rows.get(ref)}")
    for ref in sorted(set(saved_rows) - set(live_rows)):
        findings.append(f"CPL drift: extra saved ref {ref} missing from live .epcb2")

    if findings:
        print(f"Result: **FAIL** ({len(findings)} findings)")
        for f in findings:
            print(f"- {f}")
        return 1

    print(f"Result: **PASS** (hashes fresh; all {len(live_rows)} SMD CPL refs match live .epcb2)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
