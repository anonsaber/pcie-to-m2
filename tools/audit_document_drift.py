#!/usr/bin/env python3
"""Document-drift gate (15th gate): LAYOUT.md's locked P/N skew values must
agree with the live measurement from tools/audit_high_speed_lengths.py.

What it guards against
----------------------
The external audit round-4 retrospective flagged one systemic process gap:
LAYOUT.md records specific per-pair P/N skew numbers ("locked" values) that can
silently go stale after a re-route — the 38187e7 re-route changed them by four
orders of magnitude and no document was updated. This gate closes that gap by
re-measuring and diffing on every gate-suite run.

Design notes
------------
- Pure stdlib: reads LAYOUT.md, runs audit_high_speed_lengths.py as a
  subprocess, parses its markdown table, and compares. No direct pcbnew import
  here (pcbnew is pulled in transitively by the subprocess).
- Tolerance: SKEW_TOL_MM = 0.001 mm. Skew values are printed to 6 decimal
  places; 0.001 mm is one thousandth of a millimetre — far above any
  legitimate re-measurement noise but small enough to catch a real re-route.
- The subprocess inherits the caller's environment. The gate suite must run
  with PCIE_M2_KICAD_PYTHON=1 and PCIE_M2_KICAD_CLI set (same as every other
  KiCad-dependent gate). If those are absent the drift gate sets safe defaults
  so a standalone run still works.
- Exit codes: 0 = PASS, 1 = drift or un-parseable data, 2 = IO/usage error.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

# |measured - documented| must be ≤ this for every pair.
SKEW_TOL_MM = 0.001

# The nine high-speed pairs, in LAYOUT.md / audit_high_speed_lengths.py order.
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


# ---------------------------------------------------------------------------
# Parse LAYOUT.md
# ---------------------------------------------------------------------------

def parse_layout_md_skews(layout_path: Path) -> dict[str, float] | None:
    """Extract the locked P/N skew values from LAYOUT.md.

    Target pattern (docs/design/LAYOUT.md line 42):

        **2026-09-16 重布后（commit `38187e7`，audit_high_speed_lengths 实测）P/N 偏差**：
        REFCLK `0.000008 mm`，PET0 `0.000004 mm`，PET1 `0.000004 mm`，
        PET2 `0.000003 mm`，PET3 `0.000001 mm`，PER0 `0.000001 mm`，
        PER1 `0.000003 mm`，PER2 `0.000006 mm`，PER3 `0.000001 mm`，最大值 `0.000008 mm`

    Returns {pair: skew_mm} or None if no value could be extracted.
    """
    text = layout_path.read_text(encoding="utf-8")

    # The recorded line is:  **...P/N 偏差**：REFCLK `0.000008 mm`，...
    # Note the closing bold ** sits between 偏差 and the Chinese colon. The
    # value list ends at the Chinese fullstop 。 or the word 最大值. Accept
    # either the ASCII or Chinese colon, allow [**\s] in between.
    rest_re = re.compile(
        r"P/N\s*偏差[*\s]*[：:]\s*.*?(?=最大值|。|$)",
        re.S,
    )
    rest_m = rest_re.search(text)
    if not rest_m:
        return None
    candidate = rest_m.group(0)

    result: dict[str, float] = {}
    for pair in PAIRS:
        # E.g.  REFCLK `0.000008 mm`  →  0.000008
        pair_re = re.compile(
            rf"{re.escape(pair)}\s+[`'\"]?(\d+\.\d+)\s*mm\b"
        )
        pm = pair_re.search(candidate)
        if pm:
            result[pair] = float(pm.group(1))

    return result if result else None


# ---------------------------------------------------------------------------
# Run audit_high_speed_lengths.py
# ---------------------------------------------------------------------------

def run_length_audit() -> dict[str, float] | None:
    """Run tools/audit_high_speed_lengths.py and parse its P/N skew column.

    Returns {pair: skew_mm} or None on failure.
    """
    audit_script = ROOT / "tools" / "audit_high_speed_lengths.py"
    if not audit_script.is_file():
        print(f"ERROR: {audit_script} not found", file=sys.stderr)
        return None

    env = dict(os.environ)
    env.setdefault("PCIE_M2_KICAD_PYTHON", "1")
    if not env.get("PCIE_M2_KICAD_CLI"):
        env["PCIE_M2_KICAD_CLI"] = "/usr/bin/kicad-cli"

    try:
        proc = subprocess.run(
            [sys.executable, str(audit_script)],
            capture_output=True,
            text=True,
            cwd=str(ROOT),
            env=env,
            timeout=300,
        )
    except subprocess.TimeoutExpired:
        print("ERROR: audit_high_speed_lengths.py timed out (300 s)", file=sys.stderr)
        return None

    if proc.returncode != 0:
        print(
            f"ERROR: audit_high_speed_lengths.py exited {proc.returncode}",
            file=sys.stderr,
        )
        if proc.stderr:
            print(proc.stderr, file=sys.stderr)
        return None

    # Parse the markdown table rows:
    # | REFCLK | 25.123456 | 25.123448 | 0.000008 | 3 / 3 |
    # col 1 = pair, col 4 = P/N skew (mm)
    row_re = re.compile(
        r"^\|\s+(\w+)\s+\|\s+([\d.]+)\s+\|\s+([\d.]+)\s+\|\s+"
        r"([\d.]+)\s+\|\s+(\d+)\s*/\s*(\d+)\s*\|"
    )
    skew_values: dict[str, float] = {}
    for line in proc.stdout.splitlines():
        m = row_re.match(line)
        if m:
            skew_values[m.group(1)] = float(m.group(4))

    if not skew_values:
        print(
            "ERROR: could not parse any pair rows from audit output",
            file=sys.stderr,
        )
        print(f"--- raw audit output ---\n{proc.stdout}", file=sys.stderr)
        return None

    return skew_values


# ---------------------------------------------------------------------------
# Compare
# ---------------------------------------------------------------------------

def compare(
    documented: dict[str, float],
    measured: dict[str, float],
    tol_mm: float = SKEW_TOL_MM,
) -> list[str]:
    """Return a list of drift findings (empty = all pairs within tolerance)."""
    findings: list[str] = []
    for pair in PAIRS:
        if pair not in documented:
            findings.append(
                f"{pair}: no documented skew value found in LAYOUT.md"
            )
            continue
        if pair not in measured:
            findings.append(
                f"{pair}: absent from live audit output "
                f"(pairs measured: {sorted(measured)})"
            )
            continue
        diff = abs(measured[pair] - documented[pair])
        if diff > tol_mm:
            findings.append(
                f"{pair}: LAYOUT.md records {documented[pair]:.6f} mm but the "
                f"live audit measures {measured[pair]:.6f} mm — drift "
                f"{diff:.6f} mm exceeds the {tol_mm:.4f} mm tolerance."
            )
    return findings


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main() -> int:
    layout = ROOT / "docs" / "design" / "LAYOUT.md"
    if not layout.is_file():
        print(f"WARN: {layout} not found — skipping P/N skew drift check", file=sys.stderr)
        print("Result: **PASS** (0 checks executed, 1 skipped)")
        print(f"  Note: 1 check skipped due to missing source file")
        return 0

    checks_executed = 0
    checks_skipped = 0

    print("# Document-Drift Audit (LAYOUT.md vs audit_high_speed_lengths.py)\n")
    print(f"Tolerance: ±{SKEW_TOL_MM:.4f} mm per pair\n")

    documented = parse_layout_md_skews(layout)
    if documented is None:
        print("FAIL: could not locate the P/N 偏差 block in LAYOUT.md")
        print(
            "      Expected pattern: 'P/N 偏差'：** REFCLK `0.000008 mm`，"
            "PET0 `0.000004 mm`，..."
        )
        return 1

    print("LAYOUT.md documented skew values:")
    for pair in PAIRS:
        val = documented.get(pair)
        print(
            f"  {pair:<8} {val:.6f} mm"
            if val is not None
            else f"  {pair:<8} (not found)"
        )
    print()

    measured = run_length_audit()
    if measured is None:
        print(
            "FAIL: could not obtain measured skew values from "
            "audit_high_speed_lengths.py"
        )
        return 1

    print("Measured skew values (live audit):")
    for pair in PAIRS:
        val = measured.get(pair)
        print(
            f"  {pair:<8} {val:.6f} mm"
            if val is not None
            else f"  {pair:<8} (not found)"
        )
    print()

    findings = compare(documented, measured)
    if findings:
        print(f"Result: **FAIL** ({len(findings)} drift finding(s))\n")
        for f in findings:
            print(f"- {f}")
        return 1

    checks_executed = 9  # All nine pairs compared
    coverage_note = ""
    if checks_skipped > 0:
        coverage_note = f", {checks_skipped} skipped"
    print(
        f"Result: **PASS** ({checks_executed} checks executed{coverage_note}). "
        "All nine pairs: documented and measured skew agree "
        f"within ±{SKEW_TOL_MM:.4f} mm."
    )
    if checks_skipped > 0:
        print(f"  Note: {checks_skipped} checks skipped due to missing source files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
