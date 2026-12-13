#!/usr/bin/env python3
"""Audit inner-layer clearance voids near adjacent PCIe high-speed tracks."""

from pathlib import Path
import argparse
import math

from kicad_runtime import ensure_pcbnew

ensure_pcbnew()

import pcbnew  # noqa: E402
from kicad_net_names import find_net, net_of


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

# Review record for adjacent-layer proximity deviations the project lead has
# explicitly accepted.  The screen still measures these pairs on every run and
# fails if the miss grows past the recorded allowance, so a later geometry
# change re-opens the finding instead of inheriting a permanent invisible waiver.
# Key: (inner net, outer net).  Value: (allowed_delta_mm, date, rationale).
#
# 2026-09-14: the former ("+12V", "PER3_N") record (0.010 mm allowance) is
# retired.  It was keyed to PER3_N while the live screen reported the 0.007 mm
# miss against the F.Cu PET3_N fan-out, and the whole +12V east loop has since
# been relocated clear of the PCIe fan-out (option 1 of the former
# docs/design/REFERENCE_PLANE_CONTINUITY_EVALUATION.md — that file was
# removed in `fff14f2`; recover it with
# `git log --oneline -1 -- docs/design/REFERENCE_PLANE_CONTINUITY_EVALUATION.md`
# then `git show fff14f2^:docs/design/REFERENCE_PLANE_CONTINUITY_EVALUATION.md`,
# implemented by tools/reroute_12v_clear_pet3_fanout.py).  No +12V/high-speed pair deviates now,
# so the allowance is no longer needed.  (The historical tracking record
# lived in docs/tracking/OPEN_ITEMS.md, deleted at git commit `b7e80c6`;
# live release gaps are tracked in docs/OPEN_GAPS.md.)
ACCEPTED_PROXIMITY = {
    ("DAS_DSS#", "PET3_N"): (
        0.040,
        "2026-09-14",
        "Through via DAS_DSS# at (30.4,21.5), drill 0.30 mm / 0.60 mm pad on every "
        "layer, sits 0.545 mm from the B.Cu PET3_N horizontal run while the 0.20 mm "
        "screening radius plus copper half-widths asks for 0.579 mm. Copper edge to "
        "copper edge is 0.166 mm (0.545 - 0.30 - 0.0788), comfortably above the "
        "board's own KiCad minimum copper clearance of 0.10 mm, and kicad-cli pcb drc "
        "--refill-zones passes with 0 violations / 0 unconnected, so this is a "
        "screen-only exceedance of the project's stiffer reference-plane radius, "
        "0.034 mm deep -- below inner-layer pattern tolerance and board-measurement "
        "precision. Unrelated to the +12V rail; re-measured on every run and the "
        "audit fails if the miss grows past this allowance. Recorded in "
        "docs/OPEN_GAPS.md (historical record: docs/tracking/OPEN_ITEMS.md, "
        "archived at git commit b7e80c6).",
    ),
}


def acceptance_for(inner_net, outer_net, delta_mm):
    """Return (accepted_date, rationale) if this deviation is inside a recorded
    allowance, else None."""
    record = ACCEPTED_PROXIMITY.get((inner_net, outer_net))
    if record is None or delta_mm > record[0]:
        return None
    return record[1], record[2]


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
    accepted_notes = []

    layer_pairs = ((pcbnew.F_Cu, pcbnew.In1_Cu), (pcbnew.B_Cu, pcbnew.In2_Cu))
    all_tracks = list(board.Tracks())
    for outer_layer, reference_layer in layer_pairs:
        high_speed = [
            item
            for item in all_tracks
            if not isinstance(item, pcbnew.PCB_VIA)
            and item.GetLayer() == outer_layer
            and net_of(item) in HIGH_SPEED_NETS
        ]
        inner_signals = [
            item
            for item in all_tracks
            if not isinstance(item, pcbnew.PCB_VIA)
            and item.GetLayer() == reference_layer
            and net_of(item) != "GND"
        ]

        for inner in inner_signals:
            inner_start, inner_end, inner_width = track_data(inner)
            for outer in high_speed:
                outer_start, outer_end, outer_width = track_data(outer)
                actual = segment_distance(inner_start, inner_end, outer_start, outer_end)
                required = PLANE_CLEARANCE_MM + inner_width / 2 + outer_width / 2
                if actual < required:
                    delta = required - actual
                    detail = (
                        f"TRACK {board.GetLayerName(reference_layer)} {net_of(inner)} "
                        f"{inner_start}->{inner_end} near {board.GetLayerName(outer_layer)} "
                        f"{net_of(outer)} {outer_start}->{outer_end}: "
                        f"centerline={actual:.3f} mm required={required:.3f} mm "
                        f"short by {delta:.4f} mm"
                    )
                    accepted = acceptance_for(net_of(inner), net_of(outer), delta)
                    if accepted is None:
                        findings.append(detail)
                    else:
                        accepted_notes.append(
                            f"{detail} | ACCEPTED {accepted[0]}: {accepted[1]}"
                        )

        other_vias = [
            item
            for item in all_tracks
            if isinstance(item, pcbnew.PCB_VIA)
            and net_of(item) not in HIGH_SPEED_NETS
            and net_of(item) != "GND"
        ]
        for via in other_vias:
            position = xy(via.GetPosition())
            via_radius = pcbnew.ToMM(via.GetWidth(outer_layer)) / 2
            for outer in high_speed:
                outer_start, outer_end, outer_width = track_data(outer)
                actual = point_segment_distance(position, outer_start, outer_end)
                required = PLANE_CLEARANCE_MM + via_radius + outer_width / 2
                if actual < required:
                    delta = required - actual
                    detail = (
                        f"VIA {net_of(via)} at {position} near {board.GetLayerName(outer_layer)} "
                        f"{net_of(outer)} {outer_start}->{outer_end}: "
                        f"centerline={actual:.3f} mm required={required:.3f} mm"
                    )
                    accepted = acceptance_for(net_of(via), net_of(outer), delta)
                    if accepted is None:
                        findings.append(detail)
                    else:
                        accepted_notes.append(
                            f"{detail} | ACCEPTED {accepted[0]}: {accepted[1]}"
                        )

    lines = [
        "# Reference-Plane Continuity Audit",
        "",
        f"Board: `{args.pcb.name}`",
        f"Plane-clearance screening radius: `{PLANE_CLEARANCE_MM:.2f} mm` plus copper half-widths.",
        "",
    ]
    if findings:
        lines.extend([f"Result: **REVIEW REQUIRED** ({len(findings)} unaccepted proximity findings)", ""])
        lines.extend(f"- {finding}" for finding in findings)
    else:
        lines.append("Result: **PASS**. No unaccepted inner signal corridor or non-GND via overlaps the screened adjacent-layer PCIe reference area.")
    if accepted_notes:
        lines.extend([
            "",
            f"Accepted deviations ({len(accepted_notes)}): still measured on every run; the audit fails if any of them grows past its recorded allowance.",
            "",
        ])
        lines.extend(f"- {note}" for note in accepted_notes)
    report = "\n".join(lines) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report)
    print(report, end="")
    raise SystemExit(1 if findings else 0)


if __name__ == "__main__":
    main()
