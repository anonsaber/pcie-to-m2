#!/usr/bin/env python3
"""Zero-dependency documentation hygiene and repo-specific invariant gate.

Enforces Bucket-2 mechanical rules so they never drift into prose-only hopes:
  1. AGENTS.md size budget (<= 4096 bytes).
  2. No file:line anchors in active Markdown docs (use path::symbol instead).
  3. No broken relative Markdown links across all Markdown files.
  4. Single-source-of-truth hygiene (no docs/archive/, cn-mirror/, AGENTS_CN.md,
     or dangling references to deleted Bucket-1/historical docs).
  5. PCIe_to_M2.kicad_pro netclass clearances >= 0.102 mm (JLCPCB 4-layer floor).
  6. tools/generate_panel.py FIN_HARD_LIMIT <= 38.5 and SAW_Y < 0 (top-edge only).
  7. kicad-review.toml [checks] keys strictly match Cameronrlewis/kicad-review@v1.
  8. .github/workflows/repo-gates-kicad10.yml Docker UID/HOME guard, no xvfb-run
     (absent in kicad/kicad:10.0.6-full), and no unconditional top-level wx.App(
     in tools/verify_lib_footprint_equivalence.py.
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
    r"(?<![A-Za-z0-9_/:])([A-Za-z0-9_./-]+\.(?:py|md|kicad_pcb|kicad_sch|kicad_pro|toml|yml|yaml|json|csv|dxf)):(\d+)(?!\d*:\d)"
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


def check_kicad_pro_clearances(findings: list[str]) -> int:
    pro_path = ROOT / "PCIe_to_M2.kicad_pro"
    data = json.loads(pro_path.read_text(encoding="utf-8"))
    classes = data.get("net_settings", {}).get("classes", [])
    if not classes:
        findings.append("PCIe_to_M2.kicad_pro: net_settings.classes is empty")
        return 1
    checks = 0
    for cls in classes:
        checks += 1
        name = cls.get("name", "<unnamed>")
        clearance = cls.get("clearance")
        if clearance is None or float(clearance) < MIN_CLEARANCE_MM:
            findings.append(
                f"PCIe_to_M2.kicad_pro: netclass '{name}' clearance {clearance} mm < {MIN_CLEARANCE_MM} mm JLCPCB floor"
            )
    return checks


def check_panel_invariants(findings: list[str]) -> int:
    panel_py = ROOT / "tools" / "generate_panel.py"
    tree = ast.parse(panel_py.read_text(encoding="utf-8"), filename=str(panel_py))
    values: dict[str, float] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in ("FIN_HARD_LIMIT", "SAW_Y"):
                try:
                    values[name] = float(ast.literal_eval(node.value))
                except (ValueError, TypeError):
                    pass
    checks = 2
    if "FIN_HARD_LIMIT" not in values or values["FIN_HARD_LIMIT"] > 38.5:
        findings.append(
            f"tools/generate_panel.py: FIN_HARD_LIMIT={values.get('FIN_HARD_LIMIT')} exceeds 38.5 mm hard limit"
        )
    if "SAW_Y" not in values or values["SAW_Y"] >= 0:
        findings.append(
            f"tools/generate_panel.py: SAW_Y={values.get('SAW_Y')} must be < 0 (top-edge process strip only)"
        )
    return checks


def check_kicad_review_toml(findings: list[str]) -> int:
    toml_path = ROOT / "kicad-review.toml"
    data = tomllib.loads(toml_path.read_text(encoding="utf-8"))
    checks_tbl = data.get("checks", {})
    checks = 0
    for key, val in checks_tbl.items():
        checks += 1
        if key not in VALID_KICAD_REVIEW_KEYS:
            findings.append(
                f"kicad-review.toml: invalid checks.{key} — allowed @v1 keys: {sorted(VALID_KICAD_REVIEW_KEYS)}"
            )
        if val not in VALID_KICAD_REVIEW_VALUES:
            findings.append(
                f"kicad-review.toml: invalid checks.{key}='{val}' — allowed: {sorted(VALID_KICAD_REVIEW_VALUES)}"
            )
    return max(checks, 1)


def check_ci_workflow_invariants(findings: list[str]) -> int:
    wf_path = ROOT / ".github" / "workflows" / "repo-gates-kicad10.yml"
    text = wf_path.read_text(encoding="utf-8")
    checks = 4
    if '-u "$(id -u):$(id -g)"' not in text:
        findings.append("repo-gates-kicad10.yml: docker run missing -u \"$(id -u):$(id -g)\"")
    if "-e HOME=/tmp" not in text:
        findings.append("repo-gates-kicad10.yml: docker run missing -e HOME=/tmp")
    if "xvfb-run" in text:
        findings.append("repo-gates-kicad10.yml: xvfb-run is absent in kicad/kicad:10.0.6-full; guard wx.App in Python instead")
    vlib = ROOT / "tools" / "verify_lib_footprint_equivalence.py"
    vlib_tree = ast.parse(vlib.read_text(encoding="utf-8"), filename=str(vlib))
    for node in vlib_tree.body:
        if isinstance(node, (ast.Assign, ast.Expr)) and "wx.App(" in ast.unparse(node):
            findings.append("tools/verify_lib_footprint_equivalence.py: unconditional top-level wx.App() crashes headless Linux Docker")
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
    checks += check_kicad_pro_clearances(findings)
    checks += check_panel_invariants(findings)
    checks += check_kicad_review_toml(findings)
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
