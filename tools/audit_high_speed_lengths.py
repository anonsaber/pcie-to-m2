#!/usr/bin/env python3
"""Report formal PCIe pair copper lengths, P/N skew, and via counts.

Verdict gate (added 2026-10-20): the report ends in a PASS/FAIL verdict line and
the process exits 1 on any breach.  Before this change the script always exited 0
and printed only the table, so a routing regression was invisible to any check
that inspects a verdict line or an exit code.

Threshold: SKEW_TOL_MM = 0.001 mm, the same magnitude lock already used by
tools/audit_document_drift.py.  Magnitude lock with tolerance (AGENTS.md §4.4),
not a decimal-precise value.  The markdown table above the verdict line is
unchanged byte-for-byte so the drift gate's row regex and the channel analyzer's
ROW.fullmatch keep parsing it.

Exit codes: 0 = PASS, 1 = threshold breach or a pair with no copper at all.
"""

from pathlib import Path
import argparse
import sys

from kicad_runtime import ensure_pcbnew

ensure_pcbnew()

import pcbnew  # noqa: E402
from kicad_net_names import find_net, net_of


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


def net_metrics(board, net_name):
    copper_length = 0.0
    via_count = 0
    for item in board.Tracks():
        if net_of(item) != net_name:
            continue
        if isinstance(item, pcbnew.PCB_VIA):
            via_count += 1
        else:
            copper_length += pcbnew.ToMM(item.GetLength())
    return copper_length, via_count


# Magnitude lock (AGENTS.md §4.4): maximum allowed intra-pair P/N copper skew.
# Same value as SKEW_TOL_MM in tools/audit_document_drift.py.
SKEW_TOL_MM = 0.001


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pcb", nargs="?", type=Path, default=Path("PCIe_to_M2.kicad_pcb"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.pcb.resolve()))
    rows = []
    for pair in PAIRS:
        p_length, p_vias = net_metrics(board, f"{pair}_P")
        n_length, n_vias = net_metrics(board, f"{pair}_N")
        rows.append(
            (pair, p_length, n_length, abs(p_length - n_length), p_vias, n_vias)
        )

    lines = [
        "# Formal High-Speed Length Audit",
        "",
        f"Board: `{args.pcb.name}`",
        "",
        "Copper length excludes vertical distance through vias; via count is reported separately.",
        "",
        "| Pair | P length (mm) | N length (mm) | P/N skew (mm) | Vias P/N |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    lines.extend(
        f"| {pair} | {p_length:.6f} | {n_length:.6f} | {skew:.6f} | {p_vias} / {n_vias} |"
        for pair, p_length, n_length, skew, p_vias, n_vias in rows
    )
    lines.extend(
        [
            "",
            f"Maximum measured intra-pair copper skew: `{max(row[3] for row in rows):.6f} mm`.",
        ]
    )

    # Verdict: count before compare (AGENTS.md §6.2), fail-closed (§6.3).
    violations = [
        (pair, skew) for pair, _, _, skew, _, _ in rows if skew > SKEW_TOL_MM
    ]
    empty = [pair for pair, p_length, n_length, _, _, _ in rows
             if p_length == 0.0 and n_length == 0.0]
    lines.extend(
        [
            "",
            f"Verdict threshold: maximum intra-pair P/N copper skew must be "
            f"≤ `{SKEW_TOL_MM} mm` (magnitude lock, ±{SKEW_TOL_MM} mm).",
        ]
    )
    if empty:
        lines.append(
            f"Result: **FAIL** ({len(rows)} pairs measured, "
            f"{len(empty)} pair(s) with no copper) — no P/N tracks on the "
            f"board for: {', '.join(empty)}."
        )
    elif violations:
        lines.append(
            f"Result: **FAIL** ({len(rows)} pairs measured, "
            f"{len(violations)} pair(s) over threshold). Details:"
        )
        for pair, skew in violations:
            lines.append(
                f"- {pair}: P/N copper skew {skew:.6f} mm exceeds "
                f"{SKEW_TOL_MM} mm."
            )
    else:
        lines.append(
            f"Result: **PASS** ({len(rows)} pairs measured). "
            f"Maximum intra-pair P/N copper skew "
            f"`{max(row[3] for row in rows):.6f} mm` ≤ "
            f"`{SKEW_TOL_MM} mm`."
        )

    report = "\n".join(lines) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report)
    print(report, end="")
    return 1 if (violations or empty) else 0


if __name__ == "__main__":
    sys.exit(main())
