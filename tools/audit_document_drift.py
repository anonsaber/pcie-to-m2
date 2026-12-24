#!/usr/bin/env python3
"""Document-drift & zero-implicit-waiver gate: verifies DESIGN.md claims against
live PCIe_to_M2_native/pcb/PCB1.epcb2 measurements AND enforces AGENTS.md's ban
on implicit/default-on waivers across all tools/audit_*.py scripts.

Guards enforced
---------------
1. Exact 6-decimal P/N skew sync (DESIGN.md vs tools/audit_high_speed_lengths.py,
   tolerance ±0.000005 mm, including the Max value).
2. Live TEARDROP primitive count sync (DESIGN.md vs PCB1.epcb2).
3. Mechanical hole sync (DESIGN.md must not claim standalone H6/H7 when PCB1.epcb2
   only has standalone H3-H5 + J2 built-in locating holes).
4. In1.Cu +3V3 trunk width range sync (DESIGN.md min-max width vs live PCB1.epcb2).
5. Zero implicit waivers AST audit across all tools/audit_*.py:
   - No `--allow-*` CLI flag may set `default=True`.
   - Any script defining `ACCEPTED_*` / `WAIVED_*` / `EXEMPT_*` MUST declare at
     least one `--allow-*` flag and gate usage behind an explicit `allow_*` flag.
"""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eprj3_parser import LAYER_IN1, MIL_TO_MM, get_main_doc

# Exact 6-decimal match tolerance (5 nm — catches any real drift like 0.000062 vs 0.000000).
SKEW_TOL_MM = 0.000005

PAIRS = (
    "REFCLK",
    "PET0",
    "PET1",
    "PET2",
    "PET3",
    "PER0",
    "PER1",
    "PER2",
    "PER3",
)

ROOT = Path(__file__).resolve().parent.parent
NATIVE_PCB = ROOT / "PCIe_to_M2_native" / "pcb" / "PCB1.epcb2"
WAIVER_PREFIXES = ("ACCEPTED_", "WAIVED_", "EXEMPT_")


# ---------------------------------------------------------------------------
# 1. P/N skew sync
# ---------------------------------------------------------------------------

def parse_layout_md_skews(layout_path: Path) -> dict[str, float] | None:
    text = layout_path.read_text(encoding="utf-8")
    rest_re = re.compile(
        r"P/N\s*(?:Skew|\u504f\u5dee)[*\s]*[\uff1a:]\s*.*?(?:\n|$)",
        re.S | re.I,
    )
    rest_m = rest_re.search(text)
    if not rest_m:
        return None
    candidate = rest_m.group(0)

    result: dict[str, float] = {}
    for pair in PAIRS:
        pair_re = re.compile(rf"{re.escape(pair)}\s+[`'\"]?(\d+\.\d+)\s*mm\b")
        pm = pair_re.search(candidate)
        if pm:
            result[pair] = float(pm.group(1))

    return result if result else None


def parse_layout_md_max_skew(layout_path: Path) -> float | None:
    text = layout_path.read_text(encoding="utf-8")
    rest_re = re.compile(
        r"P/N\s*(?:Skew|\u504f\u5dee)[*\s]*[\uff1a:]\s*.*?(?:\n|$)",
        re.S | re.I,
    )
    rest_m = rest_re.search(text)
    if not rest_m:
        return None
    max_m = re.search(r"Max\s+[`'\"]?(\d+\.\d+)\s*mm\b", rest_m.group(0))
    return float(max_m.group(1)) if max_m else None


def run_length_audit() -> dict[str, float] | None:
    audit_script = ROOT / "tools" / "audit_high_speed_lengths.py"
    if not audit_script.is_file():
        print(f"ERROR: {audit_script} not found", file=sys.stderr)
        return None

    try:
        proc = subprocess.run(
            [sys.executable, str(audit_script)],
            capture_output=True,
            text=True,
            cwd=str(ROOT),
            env=dict(os.environ),
            timeout=300,
        )
    except subprocess.TimeoutExpired:
        print("ERROR: audit_high_speed_lengths.py timed out (300 s)", file=sys.stderr)
        return None

    if proc.returncode != 0:
        print(f"ERROR: audit_high_speed_lengths.py exited {proc.returncode}", file=sys.stderr)
        if proc.stderr:
            print(proc.stderr, file=sys.stderr)
        return None

    row_re = re.compile(
        r"^\|\s+(\w+)\s+\|\s+([\d.]+)\s+\|\s+([\d.]+)\s+\|\s+"
        r"([\d.]+)\s+\|\s+(\d+)\s*/\s*(\d+)\s*\|"
    )
    skew_values: dict[str, float] = {}
    for line in proc.stdout.splitlines():
        m = row_re.match(line)
        if m:
            skew_values[m.group(1)] = float(m.group(4))

    return skew_values if skew_values else None


def compare_skews(
    documented: dict[str, float],
    doc_max: float | None,
    measured: dict[str, float],
    tol_mm: float = SKEW_TOL_MM,
) -> list[str]:
    findings: list[str] = []
    for pair in PAIRS:
        if pair not in documented:
            findings.append(f"SKEW {pair}: missing from DESIGN.md")
            continue
        if pair not in measured:
            findings.append(f"SKEW {pair}: absent from live audit output")
            continue
        diff = abs(measured[pair] - documented[pair])
        if diff > tol_mm:
            findings.append(
                f"SKEW {pair}: DESIGN.md={documented[pair]:.6f} mm vs live={measured[pair]:.6f} mm "
                f"(drift {diff:.6f} mm > {tol_mm:.6f} mm)"
            )
    if measured and doc_max is not None:
        live_max = max(measured.values())
        if abs(live_max - doc_max) > tol_mm:
            findings.append(
                f"SKEW Max: DESIGN.md={doc_max:.6f} mm vs live={live_max:.6f} mm"
            )
    return findings


# ---------------------------------------------------------------------------
# 2-4. Live PCB1.epcb2 vs DESIGN.md structural sync
# ---------------------------------------------------------------------------

def audit_pcb_doc_sync(layout_path: Path, pcb_path: Path) -> list[str]:
    findings: list[str] = []
    if not pcb_path.is_file():
        return [f"PCB file missing: {pcb_path}"]

    text = layout_path.read_text(encoding="utf-8")
    pcb = get_main_doc(pcb_path.resolve(), "PCB")

    # Guard 2: TEARDROP count
    live_teardrops = len(list(pcb.iter_type("TEARDROP")))
    td_m = re.search(r"`(\d+)`\s+`TEARDROP`\s+primitives", text)
    if not td_m:
        findings.append("TEARDROP: DESIGN.md missing '`N` `TEARDROP` primitives' declaration")
    elif int(td_m.group(1)) != live_teardrops:
        findings.append(
            f"TEARDROP: DESIGN.md claims {td_m.group(1)} teardrops but live PCB has {live_teardrops}"
        )

    # Guard 3: Mechanical holes (no stale standalone H3-H7 claim when H6/H7 are absent)
    if re.search(r"mechanical holes\s*\(`H3[–-]H7`\)", text, re.I):
        findings.append(
            "HOLES: DESIGN.md still claims standalone 'H3–H7' (native board uses H3–H5 + J2 built-in locating holes)"
        )

    # Guard 4: In1.Cu +3V3 trunk width range
    trunk_widths = [
        round(float(b["width"]) * MIL_TO_MM, 3)
        for _, b in pcb.iter_type("LINE")
        if b.get("layerId") == LAYER_IN1
        and b.get("netName") == "+3V3"
        and float(b["width"]) * MIL_TO_MM > 0.8
    ]
    if trunk_widths:
        w_min, w_max = min(trunk_widths), max(trunk_widths)
        range_m = re.search(r"`In1\.Cu`\s+`(\d+\.\d+)[–-](\d+\.\d+)\s*mm`\s+trunk", text)
        if not range_m:
            findings.append(
                f"TRUNK: DESIGN.md missing '`In1.Cu` `{w_min:.3f}–{w_max:.3f} mm` trunk' actual width range"
            )
        else:
            d_min, d_max = float(range_m.group(1)), float(range_m.group(2))
            if abs(d_min - w_min) > 0.005 or abs(d_max - w_max) > 0.005:
                findings.append(
                    f"TRUNK: DESIGN.md claims {d_min:.3f}–{d_max:.3f} mm vs live In1.Cu +3V3 {w_min:.3f}–{w_max:.3f} mm"
                )

    # Guard 4b: J2 +3V3 feed-end stitching via count sync
    j2_3v3_vias = [
        (round(float(b.get("centerX", 0)) * MIL_TO_MM, 2), round(-float(b.get("centerY", 0)) * MIL_TO_MM, 2))
        for _, b in pcb.iter_type("VIA")
        if b.get("netName") == "+3V3"
        and 24.5 <= float(b.get("centerX", 0)) * MIL_TO_MM <= 26.5
        and 1.0 <= -float(b.get("centerY", 0)) * MIL_TO_MM <= 23.5
    ]
    if j2_3v3_vias:
        sv_m = re.search(r"\+\s*`?(\d+)`?\s+stitching\s+vias", text, re.I)
        if not sv_m:
            findings.append(
                f"J2_VIAS: DESIGN.md missing '+ `{len(j2_3v3_vias)}` stitching vias' declaration"
            )
        elif int(sv_m.group(1)) != len(j2_3v3_vias):
            findings.append(
                f"J2_VIAS: DESIGN.md claims {sv_m.group(1)} stitching vias vs live J2 +3V3 feed count {len(j2_3v3_vias)}"
            )

    return findings


# ---------------------------------------------------------------------------
# 5. Zero Implicit Waivers AST Audit across all tools/audit_*.py
# ---------------------------------------------------------------------------

# Explicit mapping from waiver constant -> permitted allow_* flag identifier(s).
# Prevents an unrelated `if args.allow_other:` guard from authorizing a mapped waiver.
WAIVER_FLAG_MAP: dict[str, tuple[str, ...]] = {
    "ACCEPTED_PROXIMITY": ("allow_das_dss_pet3n", "allow_das_dss_pet3n_proximity"),
}


def _expr_guaranteed_allows(node: ast.AST) -> frozenset[str]:
    """Return the set of `allow_*` identifiers strictly guaranteed truthy when `node` is truthy.

    Accepts:
      - `allow_x` or `args.allow_x` -> {'allow_x'}
      - `A and B` -> union of guaranteed allows from A and B
    Rejects:
      - `not allow_x` -> empty set
      - `allow_x or other` -> empty set
    """
    if isinstance(node, ast.Name) and node.id.startswith("allow_"):
        return frozenset((node.id,))
    if isinstance(node, ast.Attribute) and node.attr.startswith("allow_"):
        return frozenset((node.attr,))
    if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.And):
        acc: set[str] = set()
        for v in node.values:
            acc.update(_expr_guaranteed_allows(v))
        return frozenset(acc)
    return frozenset()


def _early_exit_guaranteed_allows(stmt: ast.stmt) -> frozenset[str]:
    """Detect `if not allow_*: return/continue/break/raise` and return the guaranteed allow_* names."""
    if not isinstance(stmt, ast.If) or stmt.orelse:
        return frozenset()
    if not (isinstance(stmt.test, ast.UnaryOp) and isinstance(stmt.test.op, ast.Not)):
        return frozenset()
    if not (bool(stmt.body) and isinstance(stmt.body[-1], (ast.Return, ast.Continue, ast.Break, ast.Raise))):
        return frozenset()
    return _expr_guaranteed_allows(stmt.test.operand)


def _find_unguarded_waiver_refs(
    func_node: ast.FunctionDef,
    waiver_set: set[str],
    flag_map: dict[str, tuple[str, ...]] = WAIVER_FLAG_MAP,
) -> list[tuple[int, str]]:
    """Return (lineno, const_name) for any read of a waiver constant not guarded by its required allow_* flag."""
    unguarded: list[tuple[int, str]] = []

    def _is_authorized(const_name: str, active_allows: frozenset[str]) -> bool:
        if not active_allows:
            return False
        required = flag_map.get(const_name)
        if required is None:
            return False  # default-deny: every waiver constant must be registered in WAIVER_FLAG_MAP
        return bool(active_allows & set(required))

    def _visit_block(stmts: list[ast.stmt], active_allows: frozenset[str]) -> None:
        block_allows = active_allows
        for s in stmts:
            _visit(s, block_allows)
            block_allows = block_allows | _early_exit_guaranteed_allows(s)

    def _visit(node: ast.AST, active_allows: frozenset[str]) -> None:
        if isinstance(node, ast.If):
            branch_allows = active_allows | _expr_guaranteed_allows(node.test)
            _visit(node.test, active_allows)
            _visit_block(node.body, branch_allows)
            _visit_block(node.orelse, active_allows)
            return
        if isinstance(node, ast.IfExp):
            branch_allows = active_allows | _expr_guaranteed_allows(node.test)
            _visit(node.test, active_allows)
            _visit(node.body, branch_allows)
            _visit(node.orelse, active_allows)
            return
        if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.And):
            running_allows = active_allows
            for val in node.values:
                _visit(val, running_allows)
                running_allows = running_allows | _expr_guaranteed_allows(val)
            return
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id in waiver_set:
            if not _is_authorized(node.id, active_allows):
                unguarded.append((node.lineno, node.id))
            return
        for child in ast.iter_child_nodes(node):
            _visit(child, active_allows)

    _visit_block(func_node.body, frozenset())
    return unguarded


def audit_no_implicit_waivers(tools_dir: Path) -> list[str]:
    findings: list[str] = []
    for script in sorted(tools_dir.glob("audit_*.py")):
        if script.name == Path(__file__).name:
            continue
        source = script.read_text(encoding="utf-8")
        try:
            tree = ast.parse(source, filename=str(script))
        except SyntaxError as exc:
            findings.append(f"WAIVER_AST {script.name}: syntax error ({exc})")
            continue

        allow_flags: list[str] = []
        waiver_consts: list[str] = []

        for node in ast.walk(tree):
            # Check add_argument('--allow-...', default=True)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "add_argument":
                flag_names = [
                    a.value for a in node.args
                    if isinstance(a, ast.Constant) and isinstance(a.value, str) and a.value.startswith("--allow-")
                ]
                if flag_names:
                    allow_flags.extend(flag_names)
                    for kw in node.keywords:
                        if kw.arg == "default" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                            findings.append(
                                f"WAIVER_AST {script.name}:{node.lineno}: {flag_names[0]} has default=True (implicit waiver banned)"
                            )

        for stmt in tree.body:
            if isinstance(stmt, ast.Assign):
                for target in stmt.targets:
                    if isinstance(target, ast.Name) and target.id.startswith(WAIVER_PREFIXES):
                        waiver_consts.append(target.id)
            elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                if stmt.target.id.startswith(WAIVER_PREFIXES):
                    waiver_consts.append(stmt.target.id)

        if waiver_consts and not allow_flags:
            findings.append(
                f"WAIVER_AST {script.name}: defines {waiver_consts} without any explicit --allow-* CLI flag"
            )

        # Scope-aware check: every read of a waiver constant inside a function must be guarded by an allow_* branch
        if waiver_consts:
            waiver_set = set(waiver_consts)
            for node in tree.body:
                if isinstance(node, ast.FunctionDef):
                    for lineno, const_name in _find_unguarded_waiver_refs(node, waiver_set):
                        findings.append(
                            f"WAIVER_AST {script.name}:{lineno}: function `{node.name}` reads `{const_name}` "
                            f"outside an explicit allow_* guard"
                        )

    return findings


def main() -> int:
    layout = ROOT / "docs" / "design" / "DESIGN.md"
    if not layout.is_file():
        print(f"ERROR: {layout} not found", file=sys.stderr)
        return 2

    print("# Document-Drift & Zero-Implicit-Waiver Audit\n")
    print(f"Skew tolerance: ±{SKEW_TOL_MM:.6f} mm per pair (exact 6-decimal sync)\n")

    findings: list[str] = []

    documented = parse_layout_md_skews(layout)
    if documented is None:
        findings.append("SKEW: could not locate '**P/N Skew**:' block in DESIGN.md")
    else:
        doc_max = parse_layout_md_max_skew(layout)
        measured = run_length_audit()
        if measured is None:
            findings.append("SKEW: failed to measure live skews from audit_high_speed_lengths.py")
        else:
            findings.extend(compare_skews(documented, doc_max, measured))

    findings.extend(audit_pcb_doc_sync(layout, NATIVE_PCB))
    findings.extend(audit_no_implicit_waivers(ROOT / "tools"))

    if findings:
        print(f"Result: **FAIL** ({len(findings)} findings)\n")
        for f in findings:
            print(f"- {f}")
        return 1

    print(
        "Result: **PASS** (all 9 P/N skews + Max exact-matched, TEARDROP count synced, "
        "mechanical holes synced, In1.Cu +3V3 trunk width synced, 0 implicit waivers across tools/audit_*.py)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
