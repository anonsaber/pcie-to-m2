#!/usr/bin/env python3
"""Ensure the readable BOM and JLC evidence cover the generated assembly BOM."""

import argparse
import sys
from pathlib import Path
import re

from generate_jlc_bom_cpl import PARTS


ROOT = Path(__file__).resolve().parents[1]
BOM = ROOT / "docs/production/BOM.md"
EVIDENCE = ROOT / "docs/production/JLC_CN_EVIDENCE.md"
SCHEMATIC = ROOT / "PCIe_to_M2_native/sch/Schematic1/P1.esch2"
LEGACY_SCHEMATIC = ROOT / "unsupport-legacy/PCIe_to_M2_readonly_baseline/sch/PCIe_to_M2/PCIe_to_M2.esch2"


def main(argv: list[str] | None = None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--legacy", action="store_true", help="Check unmaintained legacy schematic (unsupport-legacy/)")
    args = ap.parse_args(argv)
    sch_path = LEGACY_SCHEMATIC if args.legacy else SCHEMATIC
    bom = BOM.read_text(encoding="utf-8")
    evidence_exists = EVIDENCE.exists()
    evidence = EVIDENCE.read_text(encoding="utf-8") if evidence_exists else ""
    findings = []
    expected_refs = set()
    checks_executed = 0
    checks_skipped = 0

    for _, refs_text, footprint, c_number, manufacturer, mpn in PARTS:
        refs = {ref.strip() for ref in refs_text.split(",")}
        expected_refs.update(refs)
        # BOM.md checks (always executed)
        for document, text in (("BOM.md", bom),):
            if c_number not in text:
                findings.append(f"{document} does not contain {c_number}")
            else:
                checks_executed += 1
            if mpn not in text:
                findings.append(f"{document} does not contain {mpn}")
            else:
                checks_executed += 1
        # Evidence checks (only if file exists)
        if evidence_exists:
            expected_url = f"https://www.jlc-smt.com/lcsc/detail/{c_number}.html"
            checks_executed += 1
            rows = [line for line in evidence.splitlines() if expected_url in line]
            if len(rows) != 1 or mpn not in rows[0]:
                findings.append(f"JLC_CN_EVIDENCE.md must pair {expected_url} with {mpn} in one row")
        else:
            checks_skipped += 1
        if footprint not in bom and footprint.split(":")[-1] not in bom:
            findings.append(f"BOM.md does not document footprint {footprint}")
        else:
            checks_executed += 1

    table_refs = set()
    for line in bom.splitlines():
        if not line.startswith("|") or "`" not in line:
            continue
        first_cell = line.split("|", 2)[1]
        table_refs.update(re.findall(r"`([A-Z][A-Z0-9_]*\d+)`", first_cell))
    missing_refs = sorted(expected_refs - table_refs)
    if missing_refs:
        findings.append(f"BOM.md component table omits assembly refs: {missing_refs}")
    else:
        checks_executed += 1

    expected_codes = {part[3] for part in PARTS}
    if evidence_exists:
        evidence_codes = set(re.findall(r"detail/(C\d+)\.html", evidence))
        if evidence_codes != expected_codes:
            findings.append(
                "JLC evidence C-number set differs: "
                f"missing={sorted(expected_codes - evidence_codes)}, "
                f"extra={sorted(evidence_codes - evidence_codes)}"
            )
        else:
            checks_executed += 1
    else:
        checks_skipped += 1

    from eprj3_parser import get_main_doc, pcb_components
    sch_doc = get_main_doc(sch_path, "SCH_PAGE")
    sch_comps = pcb_components(sch_doc)
    for reference in ("U1", "J2"):
        comp = sch_comps.get(reference)
        if not comp or ("UserDocLink" not in comp["attrs"] and "Datasheet" not in comp["attrs"]):
            findings.append(f"{reference} is missing Datasheet/UserDocLink attribute in schematic")
        else:
            checks_executed += 1

    print("# Documented BOM Coverage Audit\n")
    if findings:
        print(f"Result: **FAIL** ({len(findings)} findings)\n")
        for finding in findings:
            print(f"- {finding}")
        raise SystemExit(1)

    coverage_note = ""
    if checks_skipped > 0:
        coverage_note = f", {checks_skipped} skipped"
    print(
        f"Result: **PASS** ({checks_executed} checks executed{coverage_note}). "
        f"All {len(expected_refs)} assembly references and "
        f"{len(expected_codes)} unique JLC C-numbers are covered by the readable BOM"
        + (
            "; the domestic-site matrix pairs each C-number URL with its MPN. Footprint strings are checked in BOM.md; page content and physical land patterns are not verified by this script."
            if evidence_exists
            else "."
        )
    )
    if checks_skipped > 0:
        print(f"  Note: {checks_skipped} checks skipped due to missing source files")


if __name__ == "__main__":
    main()
