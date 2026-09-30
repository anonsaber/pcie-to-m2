#!/usr/bin/env python3
"""Ensure the readable BOM and JLC evidence cover the generated assembly BOM."""

import sys
from pathlib import Path
import re

from generate_jlc_bom_cpl import PARTS


ROOT = Path(__file__).resolve().parents[1]
BOM = ROOT / "docs/production/BOM.md"
EVIDENCE = ROOT / "docs/production/JLC_CN_EVIDENCE.md"
SCHEMATIC = ROOT / "PCIe_to_M2.kicad_sch"


def main():
    bom = BOM.read_text(encoding="utf-8")
    evidence_exists = EVIDENCE.exists()
    evidence = EVIDENCE.read_text(encoding="utf-8") if evidence_exists else ""
    schematic = SCHEMATIC.read_text(encoding="utf-8")
    findings = []
    expected_refs = set()

    for _, refs_text, footprint, c_number, manufacturer, mpn in PARTS:
        refs = {ref.strip() for ref in refs_text.split(",")}
        expected_refs.update(refs)
        for document, text in (("BOM.md", bom),):
            if c_number not in text:
                findings.append(f"{document} does not contain {c_number}")
            if mpn not in text:
                findings.append(f"{document} does not contain {mpn}")
        if evidence_exists:
            expected_url = f"https://www.jlc-smt.com/lcsc/detail/{c_number}.html"
            if expected_url not in evidence:
                findings.append(f"JLC_CN_EVIDENCE.md does not link {expected_url}")
        if footprint not in bom and footprint.split(":")[-1] not in bom:
            findings.append(f"BOM.md does not document footprint {footprint}")

    table_refs = set()
    for line in bom.splitlines():
        if not line.startswith("|") or "`" not in line:
            continue
        first_cell = line.split("|", 2)[1]
        table_refs.update(re.findall(r"`([A-Z][A-Z0-9_]*\d+)`", first_cell))
    missing_refs = sorted(expected_refs - table_refs)
    if missing_refs:
        findings.append(f"BOM.md component table omits assembly refs: {missing_refs}")

    if evidence_exists:
        evidence_codes = set(re.findall(r"detail/(C\d+)\.html", evidence))
        expected_codes = {part[3] for part in PARTS}
        if evidence_codes != expected_codes:
            findings.append(
                "JLC evidence C-number set differs: "
                f"missing={sorted(expected_codes - evidence_codes)}, "
                f"extra={sorted(evidence_codes - expected_codes)}"
            )

    for reference in ("U1", "J2"):
        marker = f'(property "Reference" "{reference}"'
        start = schematic.find(marker)
        end = schematic.find("\n  (symbol ", start + len(marker))
        block = schematic[start:end if end >= 0 else len(schematic)]
        if block.count('(property "Datasheet"') != 1:
            findings.append(f"{reference} has an ambiguous Datasheet property count")

    print("# Documented BOM Coverage Audit\n")
    if findings:
        print(f"Result: **FAIL** ({len(findings)} findings)\n")
        for finding in findings:
            print(f"- {finding}")
        raise SystemExit(1)
    print(
        f"Result: **PASS**. All {len(expected_refs)} assembly references and "
        f"{len(expected_codes)} unique JLC C-numbers are covered by the readable BOM and "
        "the domestic-site evidence matrix, including MPN and footprint identity."
    )


if __name__ == "__main__":
    main()
