#!/usr/bin/env python3
"""Audit inner-layer clearance voids near adjacent PCIe high-speed tracks."""

from pathlib import Path
import argparse
import math
import os
import sys

KICAD_ROOT = Path("/Applications/KiCad/KiCad.app/Contents")
KICAD_PYTHON = KICAD_ROOT / "Frameworks/Python.framework/Versions/3.9/bin/python3.9"
KICAD_SITE = KICAD_ROOT / "Frameworks/Python.framework/Versions/3.9/lib/python3.9/site-packages"
if os.environ.get("PCIE_M2_KICAD_PYTHON") != "1":
    if not KICAD_PYTHON.exists():
        raise SystemExit(
            "KiCad Python not found. Run this audit on a machine with KiCad installed: "
            f"{KICAD_PYTHON}"
        )
    env = dict(os.environ, PCIE_M2_KICAD_PYTHON="1")
    os.execve(str(KICAD_PYTHON), [str(KICAD_PYTHON), *sys.argv], env)
sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402


HIGH_SPEED_NETS = {
    "REFCLK_P",
    "REFCLK_N",
    "PET0_P",
    "PET0_N",
    "PET1_P",
    "PET1_N",
    "PET2_P",
    "PET2_N",
    "PET3_P",
    "PET3_N",
    "PER0_P",
    "PER0_N",
    "PER1_P",
    "PER1_N",
    "PER2_P",
    "PER2_N",
    "PER3_P",
    "PER3_N",
}

PLANE_CLEARANCE_MM = 0.20


def xy(point):
    return (pcbnew.ToMM(point.x), pcbnew.ToMM(point.y))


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


def track_data(track):
    return xy(track.GetStart()), xy(track.GetEnd()), pcbnew.ToMM(track.GetWidth())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pcb", nargs="?", type=Path, default=Path("PCIe_to_M2.kicad_pcb"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.pcb.resolve()))
    findings = []

    layer_pairs = ((pcbnew.F_Cu, pcbnew.In1_Cu), (pcbnew.B_Cu, pcbnew.In2_Cu))
    all_tracks = list(board.Tracks())
    for outer_layer, reference_layer in layer_pairs:
        high_speed = [
            item
            for item in all_tracks
            if not isinstance(item, pcbnew.PCB_VIA)
            and item.GetLayer() == outer_layer
            and item.GetNetname() in HIGH_SPEED_NETS
        ]
        inner_signals = [
            item
            for item in all_tracks
            if not isinstance(item, pcbnew.PCB_VIA)
            and item.GetLayer() == reference_layer
            and item.GetNetname() != "GND"
        ]

        for inner in inner_signals:
            inner_start, inner_end, inner_width = track_data(inner)
            for outer in high_speed:
                outer_start, outer_end, outer_width = track_data(outer)
                actual = segment_distance(inner_start, inner_end, outer_start, outer_end)
                required = PLANE_CLEARANCE_MM + inner_width / 2 + outer_width / 2
                if actual < required:
                    findings.append(
                        f"TRACK {board.GetLayerName(reference_layer)} {inner.GetNetname()} "
                        f"{inner_start}->{inner_end} near {board.GetLayerName(outer_layer)} "
                        f"{outer.GetNetname()} {outer_start}->{outer_end}: "
                        f"centerline={actual:.3f} mm required={required:.3f} mm"
                    )

        other_vias = [
            item
            for item in all_tracks
            if isinstance(item, pcbnew.PCB_VIA)
            and item.GetNetname() not in HIGH_SPEED_NETS
            and item.GetNetname() != "GND"
        ]
        for via in other_vias:
            position = xy(via.GetPosition())
            via_radius = pcbnew.ToMM(via.GetWidth(outer_layer)) / 2
            for outer in high_speed:
                outer_start, outer_end, outer_width = track_data(outer)
                actual = point_segment_distance(position, outer_start, outer_end)
                required = PLANE_CLEARANCE_MM + via_radius + outer_width / 2
                if actual < required:
                    findings.append(
                        f"VIA {via.GetNetname()} at {position} near {board.GetLayerName(outer_layer)} "
                        f"{outer.GetNetname()} {outer_start}->{outer_end}: "
                        f"centerline={actual:.3f} mm required={required:.3f} mm"
                    )

    lines = [
        "# Reference-Plane Continuity Audit",
        "",
        f"Board: `{args.pcb.name}`",
        f"Plane-clearance screening radius: `{PLANE_CLEARANCE_MM:.2f} mm` plus copper half-widths.",
        "",
    ]
    if findings:
        lines.extend([f"Result: **REVIEW REQUIRED** ({len(findings)} proximity findings)", ""])
        lines.extend(f"- {finding}" for finding in findings)
    else:
        lines.append("Result: **PASS**. No inner signal corridor or non-GND via overlaps the screened adjacent-layer PCIe reference area.")
    report = "\n".join(lines) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report)
    print(report, end="")
    raise SystemExit(1 if findings else 0)


if __name__ == "__main__":
    main()
