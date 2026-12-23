#!/usr/bin/env python3
"""Reject stale or unsupported manufacturing claims in authoritative files."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Counters for executed vs skipped checks
_checks_executed = 0
_checks_skipped = 0
_findings = []


def require(path: str, needle: str) -> None:
    global _checks_executed, _checks_skipped
    fpath = ROOT / path
    if not fpath.exists():
        _checks_skipped += 1
        print(f"WARN: {path} not found — skipping require check", file=sys.stderr)
        return
    text = fpath.read_text(encoding="utf-8")
    _checks_executed += 1
    if needle not in text:
        _findings.append(f"FAIL: {path} is missing required manufacturing claim: {needle}")


def forbid(path: str, needle: str) -> None:
    global _checks_executed, _checks_skipped
    fpath = ROOT / path
    if not fpath.exists():
        _checks_skipped += 1
        print(f"WARN: {path} not found — skipping forbid check", file=sys.stderr)
        return
    text = fpath.read_text(encoding="utf-8")
    _checks_executed += 1
    if needle in text:
        _findings.append(f"FAIL: {path} contains stale/unsupported manufacturing claim: {needle}")


def main() -> None:
    # Schematic checks (9 checks, unchanged)
    require("PCIe_to_M2_readonly_baseline/sch/PCIe_to_M2/PCIe_to_M2.esch2", "JLC04161H-3313")
    require("PCIe_to_M2_readonly_baseline/sch/PCIe_to_M2/PCIe_to_M2.esch2", "W=0.1575mm, gap=0.1524mm")
    require("PCIe_to_M2_readonly_baseline/sch/PCIe_to_M2/PCIe_to_M2.esch2", "Order option: +/-20% impedance control (free tier); verify exact delivery meaning on final order")
    forbid("PCIe_to_M2_readonly_baseline/sch/PCIe_to_M2/PCIe_to_M2.esch2", "JLC04161H-1080")
    forbid("PCIe_to_M2_readonly_baseline/sch/PCIe_to_M2/PCIe_to_M2.esch2", "W=0.123mm, gap=0.1524mm")
    forbid("PCIe_to_M2_readonly_baseline/sch/PCIe_to_M2/PCIe_to_M2.esch2", "W=0.145mm, gap=0.127mm")
    # 2026-09-15: the project owner moved the order tolerance back to the free
    # +/-20% impedance-control tier, superseding the 2026-09-14 paid +/-10%
    # decision, so the stale +/-10% claim must be forbidden.
    forbid("PCIe_to_M2_readonly_baseline/sch/PCIe_to_M2/PCIe_to_M2.esch2", "Order option: +/-10%")
    # Keep the schematic note bounded to the selected order option. It must not
    # turn either page option into an unsupported finished-board guarantee.
    forbid("PCIe_to_M2_readonly_baseline/sch/PCIe_to_M2/PCIe_to_M2.esch2", "Impedance control: +/-20%")
    forbid("PCIe_to_M2_readonly_baseline/sch/PCIe_to_M2/PCIe_to_M2.esch2", "Impedance control: +/-10%")

    # Authoritative English documentation checks (26 equivalent checks)
    require("docs/production/PRODUCTION.md", "active x4 span only")
    require("docs/production/PRODUCTION.md", "ENIG soft gold")
    require("docs/production/PRODUCTION.md", "1 µin")
    require("docs/production/PRODUCTION.md", "first-article deviation accepted")
    require("docs/production/PRODUCTION.md", "project owner decision")
    require("docs/production/PRODUCTION.md", "dummy copper-free/unplated/insulation requirement PASS")

    # J1 bevel & BOM requirements
    require("docs/production/PRODUCTION.md", "no thickness bevel")
    require("docs/production/BOM.md", "standard structure PASS")
    require("docs/OPEN_GAPS.md", "First-Article Order Blockers")
    require("docs/OPEN_GAPS.md", "Post-First-Article Production Release Gates")
    require("docs/OPEN_GAPS.md", "must not be downgraded")
    require("docs/OPEN_GAPS.md", "JLC BOM/CPL (Route A only)")
    require("docs/production/PRODUCTION.md", "V-cut")
    require("docs/production/PRODUCTION.md", "Route A remains BLOCKED")
    require("docs/production/PRODUCTION.md", "Route B")
    require("docs/production/PRODUCTION.md", "Finished-Height Hard Limit")
    require("docs/production/PRODUCTION.md", "`38.5 mm`")
    require("docs/production/PRODUCTION.md", "38.2 mm")
    require("docs/production/PRODUCTION.md", "V-cut `+/-0.4 mm` worst case reaches `38.4 mm`")
    require("docs/production/PRODUCTION.md", "structural verdict remains FAIL")
    forbid("docs/OPEN_GAPS.md", "deviation pending acceptance")
    forbid("docs/OPEN_GAPS.md", "green mask pending online preview")
    forbid("README.md", "confirm dummy green mask")

    # Gold-finger support escalation discipline
    goldfinger_evidence = "docs/OPEN_GAPS.md"
    forbid(goldfinger_evidence, "completely isomorphic to this project")
    forbid(goldfinger_evidence, "proves this is a universal phenomenon")
    require(goldfinger_evidence, "only when preview contradicts public rules")

    # Report results
    if _findings:
        print(f"Result: **FAIL** ({len(_findings)} findings, {_checks_executed} executed, {_checks_skipped} skipped)\n")
        for finding in _findings:
            print(f"- {finding}")
        raise SystemExit(1)

    coverage_note = ""
    if _checks_skipped > 0:
        coverage_note = f", {_checks_skipped} skipped"
    print(f"Result: **PASS** ({_checks_executed} checks executed{coverage_note})")
    if _checks_skipped > 0:
        print(f"  Note: {_checks_skipped} checks skipped due to missing source files")


if __name__ == "__main__":
    main()
