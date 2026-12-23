#!/usr/bin/env python3
"""Report formal PCIe pair copper lengths, P/N skew, and via counts from .epcb2.

Verdict threshold: SKEW_TOL_MM = 0.001 mm (magnitude lock matching DESIGN.md).
Exit codes: 0 = PASS, 1 = threshold breach or a pair with no copper at all.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eprj3_parser import LAYER_BOTTOM, LAYER_IN1, LAYER_IN2, LAYER_TOP, MIL_TO_MM, get_main_doc

COPPER_LAYERS = {LAYER_TOP, LAYER_BOTTOM, LAYER_IN1, LAYER_IN2}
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
SKEW_TOL_MM = 0.001


def _arc_length_mm(body: dict) -> float:
    chord = math.hypot(body["endX"] - body["startX"], body["endY"] - body["startY"]) * MIL_TO_MM
    theta = abs(math.radians(float(body.get("angle") or 0.0)))
    if theta < 1e-6 or chord == 0.0:
        return chord
    radius = chord / (2.0 * math.sin(theta / 2.0))
    return radius * theta


def net_metrics(pcb_doc, net_name: str) -> tuple[float, int]:
    copper_length = 0.0
    via_count = 0
    for _, b in pcb_doc.iter_type("LINE"):
        if b.get("layerId") in COPPER_LAYERS and b.get("netName") == net_name:
            copper_length += math.hypot(b["endX"] - b["startX"], b["endY"] - b["startY"]) * MIL_TO_MM
    for _, b in pcb_doc.iter_type("ARC"):
        if b.get("layerId") in COPPER_LAYERS and b.get("netName") == net_name:
            copper_length += _arc_length_mm(b)
    for _, b in pcb_doc.iter_type("VIA"):
        if b.get("netName") == net_name:
            via_count += 1
    return copper_length, via_count


NATIVE_PCB = Path("PCIe_to_M2_native/pcb/PCB1.epcb2")
LEGACY_PCB = Path("unsupport-legacy/PCIe_to_M2_readonly_baseline/pcb/PCIe_to_M2.epcb2")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("pcb", nargs="?", type=Path, default=None, help="Path to .epcb2 (default: native PCB1.epcb2)")
    parser.add_argument("--legacy", action="store_true", help="Audit unmaintained legacy baseline (unsupport-legacy/)")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    pcb_path = args.pcb if args.pcb is not None else (LEGACY_PCB if args.legacy else NATIVE_PCB)
    pcb_doc = get_main_doc(pcb_path.resolve(), "PCB")
    rows = []
    for pair in PAIRS:
        p_length, p_vias = net_metrics(pcb_doc, f"{pair}_P")
        n_length, n_vias = net_metrics(pcb_doc, f"{pair}_N")
        rows.append((pair, p_length, n_length, abs(p_length - n_length), p_vias, n_vias))

    lines = [
        "# Formal High-Speed Length Audit",
        "",
        f"Board: `{pcb_path.name}`",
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

    violations = [(pair, skew) for pair, _, _, skew, _, _ in rows if skew > SKEW_TOL_MM]
    empty = [pair for pair, p_length, n_length, _, _, _ in rows if p_length == 0.0 and n_length == 0.0]
    lines.extend(
        [
            "",
            f"Verdict threshold: maximum intra-pair P/N copper skew must be <= `{SKEW_TOL_MM} mm`.",
        ]
    )
    if empty:
        lines.append(
            f"Result: **FAIL** ({len(rows)} pairs measured, {len(empty)} pair(s) with no copper): {', '.join(empty)}."
        )
    elif violations:
        lines.append(f"Result: **FAIL** ({len(rows)} pairs measured, {len(violations)} pair(s) over threshold).")
        for pair, skew in violations:
            lines.append(f"- {pair}: P/N copper skew {skew:.6f} mm exceeds {SKEW_TOL_MM} mm.")
    else:
        lines.append(
            f"Result: **PASS** ({len(rows)} pairs measured). "
            f"Maximum intra-pair P/N copper skew `{max(row[3] for row in rows):.6f} mm` <= `{SKEW_TOL_MM} mm`."
        )

    report = "\n".join(lines) + "\n"
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        sys.stdout.write(report)
    return 1 if (empty or violations) else 0


if __name__ == "__main__":
    raise SystemExit(main())
