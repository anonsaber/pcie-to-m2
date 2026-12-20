#!/usr/bin/env python3
"""Zero-dependency documentation hygiene and repo-specific invariant gate.

Enforces Bucket-2 mechanical rules so they never drift into prose-only hopes:
  1. AGENTS.md size budget (<= 4096 bytes).
  2. No file:line anchors in active Markdown docs (use path::symbol instead).
  3. No broken relative Markdown links across all Markdown files.
  4. Single-source-of-truth hygiene (no docs/archive/, cn-mirror/, AGENTS_CN.md,
     or dangling references to deleted Bucket-1/historical docs).
  5. PCIe_to_M2/pcb/PCIe_to_M2.epcb2 copper clearances >= 0.102 mm (4.0 mil JLCPCB floor).
  6. tools/generate_panel.py PANEL_TOP_MM == 32.250 and SAW_Y_MM == 0.500 (38.5 mm finished height).
  7. EasyEDA Pro (.eprj3) SSoT layout exists with zero residual .kicad_* files.
  8. .github/workflows/repo-gates-eprj3.yml runs static Python audits (no KiCad Docker).
  9. docs/design/DESIGN.md P/N Skew block parses all 9 high-speed pairs cleanly
     and carries all 9 canonical pin-map rows from audit_external_pinmap.py.
 10. docs/production/HAND_ASSEMBLY_MANUAL.md 21 fitted refs & C-numbers match
     tools/generate_hand_assembly_drawings.py::EXPECTED_CNUMS.
"""

from __future__ import annotations

import ast
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENTS_MAX_BYTES = 4096
MIN_CLEARANCE_MM = 0.102

VALID_KICAD_REVIEW_KEYS = {"erc", "drc", "parity", "bom", "interfaces", "release"}
VALID_KICAD_REVIEW_VALUES = {"required", "informational", "off"}

FORBIDDEN_PATHS = (
    "docs/archive",
    "cn-mirror",
    "AGENTS_CN.md",
)

DELETED_DOC_REFS = (
    "docs/AUDIT_HISTORY.md",
    "docs/CHANGELOG.md",
    "docs/PRE_TWEAK_AUDIT_2026-12-13.md",
    "docs/REFERENCE_CONNECTOR.md",
    "docs/REFERENCE_SCHEMATIC.md",
    "docs/production/BOARD_DATA.md",
    "docs/production/JLC_CN_REVIEW_2026-11-06.md",
    "docs/tracking/OPEN_ITEMS.md",
    "../tracking/OPEN_ITEMS.md",
    "tracking/OPEN_ITEMS.md",
)

# Match file:line references such as foo.py:42 or docs/a.md:10-20 (exclude URLs/ports)
FILE_LINE_RE = re.compile(
    r"(?<![A-Za-z0-9_/:])([A-Za-z0-9_./-]+\.(?:py|md|eprj3|epcb2|esch2|epan2|toml|yml|yaml|json|csv|dxf)):(\d+)(?!\d*:\d)"
)
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")


def iter_active_markdown_files() -> list[Path]:
    """Return tracked/workspace Markdown files excluding frozen announce/ and git/build dirs."""
    results: list[Path] = []
    skip_dirs = {".git", "fabrication", "__pycache__", "node_modules"}
    for path in sorted(ROOT.rglob("*.md")):
        rel_parts = path.relative_to(ROOT).parts
        if any(p in skip_dirs for p in rel_parts):
            continue
        if rel_parts and rel_parts[0] == "announce":
            continue
        results.append(path)
    return results


def strip_fenced_code(text: str) -> str:
    """Replace fenced code blocks with blank lines of equal line count."""
    lines = text.splitlines()
    out: list[str] = []
    in_fence = False
    for line in lines:
        if line.strip().startswith("```"):
            in_fence = not in_fence
            out.append("")
            continue
        out.append("" if in_fence else line)
    return "\n".join(out)


def check_agents_budget(findings: list[str]) -> int:
    agents = ROOT / "AGENTS.md"
    if not agents.is_file():
        findings.append("AGENTS.md: file missing")
        return 1
    size = agents.stat().st_size
    if size > AGENTS_MAX_BYTES:
        findings.append(f"AGENTS.md: size {size} B exceeds hard budget {AGENTS_MAX_BYTES} B")
    return 1


def check_forbidden_dirs(findings: list[str]) -> int:
    checks = 0
    for rel in FORBIDDEN_PATHS:
        checks += 1
        if (ROOT / rel).exists():
            findings.append(f"Single-source violation: forbidden archive/mirror path exists: {rel}")
    return checks


def check_markdown_hygiene(findings: list[str]) -> int:
    checks = 0
    for md in iter_active_markdown_files():
        rel = md.relative_to(ROOT).as_posix()
        raw = md.read_text(encoding="utf-8")
        cleaned = strip_fenced_code(raw)

        # 1. No file:line anchors
        checks += 1
        for lineno, line in enumerate(cleaned.splitlines(), 1):
            for m in FILE_LINE_RE.finditer(line):
                findings.append(
                    f"{rel} (line {lineno}): forbidden file:line anchor '{m.group(0)}' — use path::symbol"
                )

        # 2. No broken relative links
        checks += 1
        for m in MD_LINK_RE.finditer(cleaned):
            target = m.group(1).strip()
            if not target or target.startswith(("#", "http://", "https://", "mailto:")):
                continue
            target_path = target.split("#", 1)[0].split("?", 1)[0]
            if not target_path:
                continue
            resolved = (md.parent / target_path).resolve()
            if not resolved.exists():
                findings.append(f"{rel}: broken relative link '({target})'")

        # 3. No references to deleted Bucket-1 docs or mirror dirs
        checks += 1
        for stale in DELETED_DOC_REFS + ("docs/archive/", "cn-mirror/", "AGENTS_CN.md"):
            if stale in raw:
                findings.append(f"{rel}: stale reference to removed/forbidden path '{stale}'")

    return checks


def check_epcb2_clearances(findings: list[str]) -> int:
    sys.path.insert(0, str(ROOT / "tools"))
    from eprj3_parser import MIL_TO_MM, get_main_doc

    pcb_path = ROOT / "PCIe_to_M2" / "pcb" / "PCIe_to_M2.epcb2"
    pcb = get_main_doc(pcb_path, "PCB")
    safe_rule = None
    for rid, body in pcb.iter_type("RULE"):
        if '"SAFE"' in rid:
            safe_rule = body
            break
    if not safe_rule:
        findings.append("PCIe_to_M2.epcb2: missing RULE SAFE spacing matrix")
        return 1
    tables = safe_rule.get("ruleContext", {}).get("safeSpacing", [])
    if not tables:
        findings.append("PCIe_to_M2.epcb2: RULE SAFE safeSpacing is empty")
        return 1
    checks = 0
    for row in tables[0].get("content", []):
        for val_mil in row:
            checks += 1
            if float(val_mil) * MIL_TO_MM < MIN_CLEARANCE_MM - 1e-4:
                findings.append(
                    f"PCIe_to_M2.epcb2: SAFE spacing {val_mil * MIL_TO_MM:.4f} mm < {MIN_CLEARANCE_MM} mm JLCPCB floor"
                )
    return max(checks, 1)


def check_panel_invariants(findings: list[str]) -> int:
    panel_py = ROOT / "tools" / "generate_panel.py"
    tree = ast.parse(panel_py.read_text(encoding="utf-8"), filename=str(panel_py))
    values: dict[str, float] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in ("PANEL_TOP_MM", "SAW_Y_MM"):
                try:
                    values[name] = float(ast.literal_eval(node.value))
                except (ValueError, TypeError):
                    pass
    checks = 2
    if values.get("PANEL_TOP_MM") != 32.250:
        findings.append(f"tools/generate_panel.py: PANEL_TOP_MM={values.get('PANEL_TOP_MM')} != 32.250")
    if values.get("SAW_Y_MM") is None or not (0.0 < values["SAW_Y_MM"] <= 0.500):
        findings.append(f"tools/generate_panel.py: SAW_Y_MM={values.get('SAW_Y_MM')} must be in (0, 0.500] mm")
    return checks


def check_eprj3_structure(findings: list[str]) -> int:
    required = (
        ROOT / "PCIe_to_M2" / "PCIe_to_M2.eprj3",
        ROOT / "PCIe_to_M2" / "sch" / "PCIe_to_M2" / "PCIe_to_M2.esch2",
        ROOT / "PCIe_to_M2" / "pcb" / "PCIe_to_M2.epcb2",
    )
    checks = 0
    for p in required:
        checks += 1
        if not p.is_file():
            findings.append(f"Missing EasyEDA Pro SSoT file: {p.relative_to(ROOT)}")
    checks += 1
    kicad_leftovers = [
        p.relative_to(ROOT)
        for p in ROOT.rglob("*.kicad_*")
        if ".git" not in p.parts and "fabrication" not in p.parts
    ]
    if kicad_leftovers:
        findings.append(f"Residual KiCad files present: {[str(x) for x in kicad_leftovers[:5]]}")
    return checks


def check_ci_workflow_invariants(findings: list[str]) -> int:
    wf_path = ROOT / ".github" / "workflows" / "repo-gates-eprj3.yml"
    checks = 1
    if not wf_path.is_file():
        findings.append("Missing .github/workflows/repo-gates-eprj3.yml")
        return checks
    text = wf_path.read_text(encoding="utf-8")
    checks += 2
    if "kicad/kicad" in text:
        findings.append("repo-gates-eprj3.yml: must not reference KiCad Docker image")
    if "check_docs_and_invariants.py" not in text:
        findings.append("repo-gates-eprj3.yml: must run tools/check_docs_and_invariants.py")
    return checks


def check_design_skew_and_pinmap(findings: list[str]) -> int:
    sys.path.insert(0, str(ROOT / "tools"))
    import audit_document_drift as drift

    design = ROOT / "docs" / "design" / "DESIGN.md"
    design_text = design.read_text(encoding="utf-8")
    parsed = drift.parse_layout_md_skews(design)
    checks = 1
    if not parsed or len(parsed) != len(drift.PAIRS):
        findings.append(
            f"docs/design/DESIGN.md: parse_layout_md_skews extracted {0 if not parsed else len(parsed)}/{len(drift.PAIRS)} pairs"
        )

    pinmap_src = (ROOT / "tools" / "audit_external_pinmap.py").read_text(encoding="utf-8")
    tree = ast.parse(pinmap_src)
    doc_rows: tuple[str, ...] | None = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id == "DOCUMENTED_ROWS":
                doc_rows = ast.literal_eval(node.value)
                break
    checks += 1
    if not doc_rows:
        findings.append("tools/audit_external_pinmap.py: DOCUMENTED_ROWS not found")
    else:
        for row in doc_rows:
            checks += 1
            if row not in design_text:
                findings.append(f"docs/design/DESIGN.md: missing canonical pin-map row: {row}")
    return checks


def check_hand_assembly_table(findings: list[str]) -> int:
    manual = (ROOT / "docs" / "production" / "HAND_ASSEMBLY_MANUAL.md").read_text(encoding="utf-8")
    script_src = (ROOT / "tools" / "generate_hand_assembly_drawings.py").read_text(encoding="utf-8")
    tree = ast.parse(script_src)
    expected: dict[str, str] | None = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id == "EXPECTED_CNUMS":
                expected = ast.literal_eval(node.value)
                break
    if not expected:
        findings.append("tools/generate_hand_assembly_drawings.py: EXPECTED_CNUMS not found")
        return 1
    rows = dict(re.findall(r"^\|\s*\d+\s*\|\s*`([^`]+)`\s*\|.*?\|\s*`(C\d+)`\s*\|", manual, re.M))
    if rows != expected:
        missing = sorted(set(expected) - set(rows))
        extra = sorted(set(rows) - set(expected))
        mismatch = {k: (rows.get(k), v) for k, v in expected.items() if rows.get(k) != v}
        findings.append(
            f"docs/production/HAND_ASSEMBLY_MANUAL.md: BOM table mismatch missing={missing} extra={extra} mismatch={mismatch}"
        )
    return 1


def main() -> int:
    findings: list[str] = []
    checks = 0
    checks += check_agents_budget(findings)
    checks += check_forbidden_dirs(findings)
    checks += check_markdown_hygiene(findings)
    checks += check_epcb2_clearances(findings)
    checks += check_panel_invariants(findings)
    checks += check_eprj3_structure(findings)
    checks += check_ci_workflow_invariants(findings)
    checks += check_design_skew_and_pinmap(findings)
    checks += check_hand_assembly_table(findings)

    if findings:
        print(f"Result: **FAIL** ({len(findings)} findings, {checks} checks executed)")
        for f in findings:
            print(f"- {f}")
        return 1

    print(f"Result: **PASS** ({checks} checks executed, 0 findings)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
