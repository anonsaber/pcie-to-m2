#!/usr/bin/env python3
"""Audit inner-layer clearance voids near adjacent PCIe high-speed tracks (.epcb2)."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eprj3_parser import LAYER_BOTTOM, LAYER_IN1, LAYER_IN2, LAYER_TOP, MIL_TO_MM, get_main_doc

HIGH_SPEED_NETS = {
    "REFCLK_P", "REFCLK_N",
    "PET0_P", "PET0_N", "PET1_P", "PET1_N", "PET2_P", "PET2_N", "PET3_P", "PET3_N",
    "PER0_P", "PER0_N", "PER1_P", "PER1_N", "PER2_P", "PER2_N", "PER3_P", "PER3_N",
}
PLANE_CLEARANCE_MM = 0.20

ACCEPTED_PROXIMITY = {
    ("DAS_DSS#", "PET3_N"): (
        0.040,
        "2026-09-14",
        "Through via DAS_DSS# at (30.4,21.5), drill 0.30 mm / 0.60 mm pad, sits 0.545 mm from B.Cu PET3_N horizontal run.",
    ),
}


def acceptance_for(inner_net: str, outer_net: str, delta_mm: float, *, allow_das_dss_pet3n: bool):
    if not allow_das_dss_pet3n:
        return None
    record = ACCEPTED_PROXIMITY.get((inner_net, outer_net))
    if record is None or delta_mm > record[0]:
        return None
    return record[1], record[2]


def dot(first, second):
    return first[0] * second[0] + first[1] * second[1]


def subtract(first, second):
    return (first[0] - second[0], first[1] - second[1])


def point_segment_distance(point, start, end):
    segment = subtract(end, start)
    length_squared = dot(segment, segment)
    if length_squared == 0:
        return math.dist(point, start)
    offset = subtract(point, start)
    ratio = max(0.0, min(1.0, dot(offset, segment) / length_squared))
    projection = (start[0] + ratio * segment[0], start[1] + ratio * segment[1])
    return math.dist(point, projection)


def orientation(first, second, third):
    return (second[0] - first[0]) * (third[1] - first[1]) - (second[1] - first[1]) * (third[0] - first[0])


def segments_intersect(first_start, first_end, second_start, second_end):
    first = orientation(first_start, first_end, second_start)
    second = orientation(first_start, first_end, second_end)
    third = orientation(second_start, second_end, first_start)
    fourth = orientation(second_start, second_end, first_end)
    return first * second <= 0 and third * fourth <= 0


def segment_distance(first_start, first_end, second_start, second_end):
    if segments_intersect(first_start, first_end, second_start, second_end):
        return 0.0
    return min(
        point_segment_distance(first_start, second_start, second_end),
        point_segment_distance(first_end, second_start, second_end),
        point_segment_distance(second_start, first_start, first_end),
        point_segment_distance(second_end, first_start, first_end),
    )


NATIVE_PCB = Path("PCIe_to_M2_native/pcb/PCB1.epcb2")
LEGACY_PCB = Path("unsupport-legacy/PCIe_to_M2_readonly_baseline/pcb/PCIe_to_M2.epcb2")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("pcb", nargs="?", type=Path, default=None, help="Path to .epcb2 (default: native PCB1.epcb2)")
    parser.add_argument("--legacy", action="store_true", help="Audit unmaintained legacy baseline (unsupport-legacy/)")
    parser.add_argument(
        "--allow-das-dss-pet3n-proximity",
        action="store_true",
        default=False,
        help="Explicitly allow documented 0.034 mm proximity between DAS_DSS# via (30.4, 21.5) and B.Cu PET3_N (<= 0.040 mm).",
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    pcb_path = args.pcb if args.pcb is not None else (LEGACY_PCB if args.legacy else NATIVE_PCB)
    pcb = get_main_doc(pcb_path.resolve(), "PCB")
    findings: list[str] = []
    accepted_notes: list[str] = []

    all_lines = pcb.iter_type("LINE")
    all_vias = pcb.iter_type("VIA")
    layer_names = {LAYER_TOP: "Top", LAYER_BOTTOM: "Bottom", LAYER_IN1: "In1.Cu", LAYER_IN2: "In2.Cu"}

    for outer_layer, reference_layer in ((LAYER_TOP, LAYER_IN1), (LAYER_BOTTOM, LAYER_IN2)):
        high_speed = [
            ((b["startX"] * MIL_TO_MM, -b["startY"] * MIL_TO_MM), (b["endX"] * MIL_TO_MM, -b["endY"] * MIL_TO_MM), b["width"] * MIL_TO_MM, b.get("netName", ""))
            for _, b in all_lines
            if b.get("layerId") == outer_layer and b.get("netName") in HIGH_SPEED_NETS
        ]
        inner_signals = [
            ((b["startX"] * MIL_TO_MM, -b["startY"] * MIL_TO_MM), (b["endX"] * MIL_TO_MM, -b["endY"] * MIL_TO_MM), b["width"] * MIL_TO_MM, b.get("netName", ""))
            for _, b in all_lines
            if b.get("layerId") == reference_layer and b.get("netName") not in ("GND", "")
        ]

        for inner_start, inner_end, inner_width, inner_net in inner_signals:
            for outer_start, outer_end, outer_width, outer_net in high_speed:
                actual = segment_distance(inner_start, inner_end, outer_start, outer_end)
                required = PLANE_CLEARANCE_MM + inner_width / 2 + outer_width / 2
                if actual < required:
                    delta = required - actual
                    detail = (
                        f"TRACK {layer_names[reference_layer]} {inner_net} "
                        f"{inner_start}->{inner_end} near {layer_names[outer_layer]} "
                        f"{outer_net}: centerline={actual:.3f} mm required={required:.3f} mm "
                        f"short by {delta:.4f} mm"
                    )
                    accepted = acceptance_for(
                        inner_net, outer_net, delta, allow_das_dss_pet3n=args.allow_das_dss_pet3n_proximity
                    )
                    if accepted is None:
                        findings.append(detail)
                    else:
                        accepted_notes.append(f"{detail} | ACCEPTED {accepted[0]}: {accepted[1]}")

        for _, v in all_vias:
            vnet = v.get("netName", "")
            if vnet in HIGH_SPEED_NETS or vnet in ("GND", ""):
                continue
            position = (float(v["centerX"]) * MIL_TO_MM, -float(v["centerY"]) * MIL_TO_MM)
            via_radius = float(v["viaDiameter"]) * MIL_TO_MM / 2.0
            for outer_start, outer_end, outer_width, outer_net in high_speed:
                actual = point_segment_distance(position, outer_start, outer_end)
                required = PLANE_CLEARANCE_MM + via_radius + outer_width / 2
                if actual < required:
                    delta = required - actual
                    detail = (
                        f"VIA {vnet} at ({position[0]:.3f}, {position[1]:.3f}) near {layer_names[outer_layer]} "
                        f"{outer_net}: centerline={actual:.3f} mm required={required:.3f} mm"
                    )
                    accepted = acceptance_for(
                        vnet, outer_net, delta, allow_das_dss_pet3n=args.allow_das_dss_pet3n_proximity
                    )
                    if accepted is None:
                        findings.append(detail)
                    else:
                        accepted_notes.append(f"{detail} | ACCEPTED {accepted[0]}: {accepted[1]}")

    active_flags = []
    if args.allow_das_dss_pet3n_proximity:
        active_flags.append("--allow-das-dss-pet3n-proximity")

    lines = [
        "# Reference-Plane Continuity Audit",
        "",
        f"Board: `{pcb_path.name}`",
        f"Plane-clearance screening radius: `{PLANE_CLEARANCE_MM:.2f} mm` plus copper half-widths.",
        "",
    ]
    if findings:
        lines.extend([f"Result: **REVIEW REQUIRED** ({len(findings)} unaccepted proximity findings)", ""])
        lines.extend(f"- {f}" for f in findings)
    else:
        flag_note = f" [ACTIVE EXCEPTIONS: {', '.join(active_flags)}]" if active_flags else ""
        lines.append(
            "Result: **PASS**. No unaccepted inner signal corridor or non-GND via overlaps "
            f"the screened adjacent-layer PCIe reference area.{flag_note}"
        )
    if accepted_notes:
        lines.extend(["", f"Accepted deviations ({len(accepted_notes)}):", ""])
        lines.extend(f"- {n}" for n in accepted_notes)
    report = "\n".join(lines) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")
    print(report, end="")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
