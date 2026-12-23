#!/usr/bin/env python3
"""Gate 15 (R7-②): BOM/CPL preview snapshot drift self-check against .eprj3."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_jlc_bom_cpl import (
    JLC_CPL_ROTATION_OVERRIDES,
    JLC_CPL_ROTATION_OVERRIDES_NATIVE,
    LEGACY_OUT,
    LEGACY_PCB,
    LEGACY_SCH,
    NATIVE_OUT,
    NATIVE_PCB,
    NATIVE_SCH,
    extract_top_smd_rows,
)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--legacy", action="store_true", help="Audit unmaintained unsupport-legacy/ BOM/CPL snapshot")
    args = ap.parse_args(argv)

    pcb_path = LEGACY_PCB if args.legacy else NATIVE_PCB
    sch_path = LEGACY_SCH if args.legacy else NATIVE_SCH
    out_dir = LEGACY_OUT if args.legacy else NATIVE_OUT
    prefix = "PCIe_to_M2_current" if args.legacy else "PCIe_to_M2_native"
    rot_overrides = JLC_CPL_ROTATION_OVERRIDES if args.legacy else JLC_CPL_ROTATION_OVERRIDES_NATIVE

    saved_cpl = out_dir / f"{prefix}_jlc_cpl_preview.csv"
    snapshot_json = out_dir / f"{prefix}_local_bom_cpl_check.json"
    snapshot_file_map = {
        f"{prefix}_jlc_bom_preview.csv": out_dir / f"{prefix}_jlc_bom_preview.csv",
        f"{prefix}_jlc_cpl_preview.csv": saved_cpl,
        f"{prefix}_front_cpl_raw.csv": out_dir / f"{prefix}_front_cpl_raw.csv",
    }

    findings: list[str] = []
    if not snapshot_json.exists() or not saved_cpl.exists():
        print(f"FAIL: missing tracked BOM/CPL preview snapshot in {out_dir}")
        return 1

    snap = json.loads(snapshot_json.read_text(encoding="utf-8"))
    for field, fpath in (("pcb_sha256", pcb_path), ("schematic_sha256", sch_path)):
        expected = snap.get(field)
        actual = hashlib.sha256(fpath.read_bytes()).hexdigest()
        if expected != actual:
            findings.append(f"{fpath.name}: snapshot {str(expected)[:12]} != actual {actual[:12]}")

    for name, fpath in snapshot_file_map.items():
        expected = snap.get("files", {}).get(name)
        actual = hashlib.sha256(fpath.read_bytes()).hexdigest()
        if expected != actual:
            findings.append(f"{name}: snapshot {str(expected)[:12]} != actual {actual[:12]}")

    live_rows = {
        r[0]: (r[1], r[2], r[3], rot_overrides.get(r[0], r[4]))
        for r in extract_top_smd_rows(pcb_path)
    }
    with saved_cpl.open(encoding="utf-8") as fh:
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

    label = "legacy" if args.legacy else "native"
    print(f"Result: **PASS** ({label}: hashes fresh; all {len(live_rows)} SMD CPL refs match live .epcb2)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
