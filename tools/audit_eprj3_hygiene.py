#!/usr/bin/env python3
"""Audit (and optionally fix) .eprj3 hygiene, EOF newlines, and branch-ref drift."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eprj3_parser import parse_log_documents

ROOT = Path(__file__).resolve().parents[1]

LEGACY_LOG_DOCS = [
    ROOT / "unsupport-legacy" / "PCIe_to_M2_readonly_baseline" / "pcb" / "PCIe_to_M2.epcb2",
    ROOT / "unsupport-legacy" / "PCIe_to_M2_readonly_baseline" / "sch" / "PCIe_to_M2" / "PCIe_to_M2.esch2",
]

LEGACY_EOF_FILES = [
    *LEGACY_LOG_DOCS,
    ROOT / "unsupport-legacy" / "PCIe_to_M2_readonly_baseline" / "PCIe_to_M2.eprj3",
    ROOT / "unsupport-legacy" / "PCIe_to_M2_readonly_baseline" / "sch" / "PCIe_to_M2" / "PCIe_to_M2.ecfg",
    ROOT / "docs" / "production" / "route_a_review.json",
    *sorted((ROOT / "unsupport-legacy" / "bom" / "jlc_preview_current").glob("*.json")),
    *sorted((ROOT / "unsupport-legacy" / "bom" / "jlc_preview_current").glob("*.csv")),
]

DOC_FILES = [
    ROOT / "AGENTS.md",
    ROOT / "README.md",
    ROOT / "ORDERING.md",
    ROOT / "docs" / "OPEN_GAPS.md",
    ROOT / "docs" / "ENGINEERING_AUDIT.md",
    ROOT / "docs" / "NEGATIVE_RESULTS.md",
    ROOT / "docs" / "design" / "DESIGN.md",
    ROOT / "docs" / "production" / "DFM_REVIEW.md",
    ROOT / "docs" / "production" / "JLC_ORDER_CHECKLIST.md",
]

RETIRED_BRANCHES = (
    "fix/audit-dfm-silkscreen-and-review",
    "fix/dfm-evidence-0c32288",
    "fix/power-sim-and-sch-drc",
    "audit/engineering-review",
    "fix/r9-geometry-and-dgate-config",
    "fix/review-findings-cleanup",
)


def _find_tombstones(path: Path) -> list[tuple[int, str, str, str]]:
    """Return (line_no, doc_uuid, rtype, rid) for empty-payload log records."""
    tombstones: list[tuple[int, str, str, str]] = []
    doc_uuid = ""
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or "||" not in line:
            continue
        h_str, b_str = line.split("||", 1)
        header = json.loads(h_str)
        rtype = str(header.get("type", ""))
        rid = str(header.get("id", ""))
        b_clean = b_str.rstrip("|").strip()
        if rtype == "DOCHEAD" and b_clean:
            doc_uuid = str(json.loads(b_clean).get("uuid", ""))
            continue
        if not b_clean or json.loads(b_clean) in (None, ""):
            tombstones.append((line_no, doc_uuid, rtype, rid))
    return tombstones


def _doc_signature(path: Path) -> list[tuple[str, str, dict]]:
    return [
        (d.doc_type, d.uuid, {k: v[1] for k, v in sorted(d.records.items())})
        for d in parse_log_documents(path)
    ]


def _fix_log_doc(path: Path) -> int:
    """Remove tombstone records (and any shadowed earlier records) safely."""
    tombstones = _find_tombstones(path)
    if not tombstones:
        return 0
    dead_keys = {(doc_uuid, rtype, rid) for _, doc_uuid, rtype, rid in tombstones}
    orig_sig = _doc_signature(path)

    kept: list[str] = []
    doc_uuid = ""
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or "||" not in line:
            kept.append(raw)
            continue
        h_str, b_str = line.split("||", 1)
        header = json.loads(h_str)
        rtype = str(header.get("type", ""))
        rid = str(header.get("id", ""))
        b_clean = b_str.rstrip("|").strip()
        if rtype == "DOCHEAD" and b_clean:
            doc_uuid = str(json.loads(b_clean).get("uuid", ""))
            kept.append(raw)
            continue
        if (doc_uuid, rtype, rid) in dead_keys:
            continue
        kept.append(raw)

    new_text = "\n".join(kept) + "\n"
    tmp_path = path.with_suffix(path.suffix + ".hygiene_tmp")
    try:
        tmp_path.write_text(new_text, encoding="utf-8")
        new_sig = _doc_signature(tmp_path)
        if new_sig != orig_sig:
            raise RuntimeError(f"Refusing to write {path}: active records would change!")
        tmp_path.replace(path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink()
    return len(tombstones)


def _fix_eof_newline(path: Path) -> bool:
    raw = path.read_bytes()
    if raw and not raw.endswith(b"\n"):
        path.write_bytes(raw + b"\n")
        return True
    return False


NATIVE_LOG_DOCS = [
    ROOT / "PCIe_to_M2_native" / "pcb" / "PCB1.epcb2",
    ROOT / "PCIe_to_M2_native" / "sch" / "Schematic1" / "P1.esch2",
    ROOT / "PCIe_to_M2_native" / "sch" / "Schematic1" / "Schematic1.ecfg",
]

NATIVE_JSON_FILES = [
    ROOT / "PCIe_to_M2_native" / "PCIe M2 Native Redraw Experiment.eprj3",
]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fix", action="store_true", help="Remove tombstones and add missing EOF newlines (--legacy only)")
    parser.add_argument("--legacy", action="store_true", help="Audit unmaintained legacy baseline in unsupport-legacy/")
    parser.add_argument(
        "--allow-native-lceda-raw-format",
        action="store_true",
        help="Explicitly authorize untouched lceda-pro append-only tombstones and non-EOF saves in PCIe_to_M2_native/",
    )
    args = parser.parse_args(argv)
    native = not args.legacy

    if args.fix and native:
        print("FAIL: --fix is prohibited on default native project (PCIe_to_M2_native/ must stay 100% lceda-pro native)")
        return 1

    if args.fix:
        for p in LEGACY_LOG_DOCS:
            removed = _fix_log_doc(p)
            if removed:
                print(f"FIXED {p.relative_to(ROOT)}: removed {removed} tombstone record(s)")
        for p in LEGACY_EOF_FILES:
            if p.exists() and _fix_eof_newline(p):
                print(f"FIXED {p.relative_to(ROOT)}: added trailing EOF newline")

    findings: list[str] = []

    if native:
        native_bom_files = [
            *sorted((ROOT / "bom" / "jlc_preview_native").glob("*.json")),
            *sorted((ROOT / "bom" / "jlc_preview_native").glob("*.csv")),
        ]
        for p in NATIVE_LOG_DOCS:
            if not p.exists():
                findings.append(f"Missing required native log doc: {p.relative_to(ROOT)}")
                continue
            parse_log_documents(p)
            tombstones = _find_tombstones(p)
            if tombstones and not args.allow_native_lceda_raw_format:
                findings.append(
                    f"{p.relative_to(ROOT)}: {len(tombstones)} lceda-pro append-only tombstone(s) are not implicitly allowed; "
                    "pass --allow-native-lceda-raw-format to explicitly authorize untouched lceda-pro saves"
                )
            if not p.read_bytes().endswith(b"\n") and not args.allow_native_lceda_raw_format:
                findings.append(
                    f"{p.relative_to(ROOT)}: missing trailing EOF newline is not implicitly allowed; "
                    "pass --allow-native-lceda-raw-format to explicitly authorize untouched lceda-pro saves"
                )
        for p in NATIVE_JSON_FILES:
            if not p.exists():
                findings.append(f"Missing required native project file: {p.relative_to(ROOT)}")
                continue
            json.loads(p.read_text(encoding="utf-8"))
            if not p.read_bytes().endswith(b"\n") and not args.allow_native_lceda_raw_format:
                findings.append(
                    f"{p.relative_to(ROOT)}: missing trailing EOF newline is not implicitly allowed; "
                    "pass --allow-native-lceda-raw-format to explicitly authorize untouched lceda-pro saves"
                )
        if not native_bom_files:
            findings.append("Missing native BOM/CPL files in bom/jlc_preview_native/")
        for p in native_bom_files:
            if not p.read_bytes().endswith(b"\n"):
                findings.append(f"{p.relative_to(ROOT)}: missing trailing EOF newline")
    else:
        for p in LEGACY_LOG_DOCS:
            for line_no, _doc_uuid, rtype, rid in _find_tombstones(p):
                findings.append(f"{p.relative_to(ROOT)}:{line_no}: tombstone record {rtype} id={rid!r}")

        for p in LEGACY_EOF_FILES:
            if not p.exists():
                findings.append(f"Missing required file: {p.relative_to(ROOT)}")
                continue
            if not p.read_bytes().endswith(b"\n"):
                findings.append(f"{p.relative_to(ROOT)}: missing trailing EOF newline")

    for p in DOC_FILES:
        if not p.exists():
            continue
        for line_no, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            for branch in RETIRED_BRANCHES:
                if branch in line:
                    low = line.lower()
                    if "historical" not in low and "merged into feat/route-45deg-bus" not in low:
                        findings.append(
                            f"{p.relative_to(ROOT)}:{line_no}: retired branch {branch!r} "
                            "must be removed or marked 'historical' / 'merged into feat/route-45deg-bus'"
                        )

    if findings:
        print("FAIL: eprj3 hygiene check found issues:")
        for f in findings:
            print(f"  - {f}")
        return 1

    if native:
        active = ["--allow-native-lceda-raw-format"] if args.allow_native_lceda_raw_format else []
        print(f"Active design exceptions: {active or 'none'}")
        print(
            f"PASS: native eprj3 hygiene verified ({len(NATIVE_LOG_DOCS)} log docs, "
            f"{len(NATIVE_JSON_FILES)} project JSONs, {len(native_bom_files)} native BOM/CPL EOF checks, "
            f"{len(DOC_FILES)} doc branch-ref checks)."
        )
        return 0

    print(
        f"PASS: legacy eprj3 hygiene verified ({len(LEGACY_LOG_DOCS)} log docs, "
        f"{len(LEGACY_EOF_FILES)} EOF checks, {len(DOC_FILES)} doc branch-ref checks; 0 tombstones, 0 drift)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
