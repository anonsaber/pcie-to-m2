#!/usr/bin/env python3
"""Lock project geometry adopted after the 2026-08-25 JLC online DFM run."""

from pathlib import Path
import math
import sys


from kicad_runtime import ensure_pcbnew

ensure_pcbnew()

import pcbnew  # noqa: E402
from kicad_net_names import find_net, net_of


BOARD = Path("PCIe_to_M2.kicad_pcb")
HIGH_SPEED_NETS = {
    "PER0_P", "PER0_N", "PER1_P", "PER1_N", "PER2_P", "PER2_N",
    "PER3_P", "PER3_N", "PET0_P", "PET0_N", "PET1_P", "PET1_N",
    "PET2_P", "PET2_N", "PET3_P", "PET3_N", "REFCLK_P", "REFCLK_N",
}
MIN_ESCAPE_WIDTH_MM = 0.105
# JLC04161H-3313: 85 ohm @ 6 mil pair gap on the JLC impedance calculator.
CONTROLLED_WIDTH_MM = 0.1575
J2_MASK_MARGIN_MM = 0.020
COMP_MASK_MARGIN_MM = 0.020
U1_EXTERNAL_THERMAL_VIAS = {
    (7.3, 12.6), (8.1, 12.6), (7.3, 16.2), (8.1, 16.2),
}
# Pre-round5 acute vertices on the 3313 geometry. The 1080 values sat at
# half-spacing 0.136 mm; 3313's 0.15495 mm pushes each P/N side outward by
# 0.019 mm, so N-side F.Cu corners drop 0.019 and P-side B.Cu corners rise 0.019.
PROHIBITED_SHARP_VERTICES = {
    ("PER0_N", pcbnew.F_Cu, (36.0, 30.645)),
    ("PER1_N", pcbnew.F_Cu, (34.0, 29.145)),
    ("PER2_N", pcbnew.F_Cu, (32.0, 27.645)),
    ("PER3_N", pcbnew.F_Cu, (30.0, 26.145)),
    ("REFCLK_P", pcbnew.B_Cu, (33.0, 7.655)),
    ("PET0_P", pcbnew.B_Cu, (37.0, 13.455)),
    ("PET1_P", pcbnew.B_Cu, (41.0, 16.455)),
    ("PET2_P", pcbnew.B_Cu, (45.0, 19.455)),
}


def mm(value):
    return pcbnew.ToMM(value)


def location(item):
    pos = item.GetPosition()
    return (round(mm(pos.x), 4), round(mm(pos.y), 4))


def endpoints(track):
    start = (round(mm(track.GetStart().x), 4), round(mm(track.GetStart().y), 4))
    end = (round(mm(track.GetEnd().x), 4), round(mm(track.GetEnd().y), 4))
    return frozenset((start, end))


def main():
    board_path = Path(sys.argv[1]) if len(sys.argv) > 1 else BOARD
    board = pcbnew.LoadBoard(str(board_path.resolve()))
    findings = []

    # H7 mechanical drill centre (board coordinates), radius 0.80 mm; the
    # adjacent 3V3 inner-layer trunk must keep at least 0.23 mm from the hole.
    hole = (26.85, 4.0)
    gaps = []
    for item in board.Tracks():
        if isinstance(item, pcbnew.PCB_VIA) or item.GetLayer() != pcbnew.In1_Cu or net_of(item) != "+3V3":
            continue
        a = (mm(item.GetStart().x), mm(item.GetStart().y))
        z = (mm(item.GetEnd().x), mm(item.GetEnd().y))
        dx, dy = z[0]-a[0], z[1]-a[1]
        length2 = dx*dx + dy*dy
        t = max(0.0, min(1.0, ((hole[0]-a[0])*dx + (hole[1]-a[1])*dy) / length2)) if length2 else 0.0
        gap = math.dist(hole, (a[0]+t*dx, a[1]+t*dy)) - 0.8 - mm(item.GetWidth())/2
        gaps.append(gap)
    if not gaps or min(gaps) < 0.23 - 0.001:
        findings.append("H7 drill to In1.Cu +3V3 clearance below 0.23 mm or trunk missing")

    # J2 +3V3 pin fanout and feed bridge: overlap avoids a tangent copper seam.
    bridge = [t for t in board.Tracks() if not isinstance(t, pcbnew.PCB_VIA)
              and t.GetLayer() == pcbnew.F_Cu and net_of(t) == "+3V3"
              and endpoints(t) == frozenset(((25.3, 22.9), (31.5, 22.9)))
              and abs(mm(t.GetWidth()) - 0.6) <= 0.001]
    fanout = [t for t in board.Tracks() if not isinstance(t, pcbnew.PCB_VIA)
              and t.GetLayer() == pcbnew.F_Cu and net_of(t) == "+3V3"
              and endpoints(t) == frozenset(((29.1249, 22.5), (31.5, 22.5)))
              and abs(mm(t.GetWidth()) - 0.3) <= 0.001]
    if len(bridge) != 1 or len(fanout) != 1:
        findings.append("J2 +3V3 bridge/fanout overlap geometry missing")

    high_speed_tracks = [
        item for item in board.Tracks()
        if not isinstance(item, pcbnew.PCB_VIA) and net_of(item) in HIGH_SPEED_NETS
    ]
    too_narrow = [item for item in high_speed_tracks if mm(item.GetWidth()) < MIN_ESCAPE_WIDTH_MM - 0.0005]
    if too_narrow:
        findings.append(f"{len(too_narrow)} high-speed segments are below {MIN_ESCAPE_WIDTH_MM:.3f} mm")
    controlled = [item for item in high_speed_tracks if math.isclose(mm(item.GetWidth()), CONTROLLED_WIDTH_MM, abs_tol=0.0005)]
    if not controlled:
        findings.append(f"No {CONTROLLED_WIDTH_MM:.4f} mm controlled-impedance high-speed segments remain")
    remaining_sharp_vertices = set()
    for track in high_speed_tracks:
        for endpoint in endpoints(track):
            for net, layer, vertex in PROHIBITED_SHARP_VERTICES:
                if (
                    net_of(track) == net
                    and track.GetLayer() == layer
                    and math.dist(endpoint, vertex) <= 0.002
                ):
                    remaining_sharp_vertices.add((net, vertex))
    if remaining_sharp_vertices:
        findings.append(
            f"Pre-round5 acute vertices remain: {sorted(remaining_sharp_vertices)}"
        )

    j2 = board.FindFootprintByReference("J2")
    if j2 is None:
        findings.append("J2 is missing")
    else:
        smd_pads = [pad for pad in j2.Pads() if pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
        custom = [pad for pad in smd_pads if pad.GetShape() == pcbnew.PAD_SHAPE_CUSTOM]
        if len(smd_pads) != 67 or {pad.GetNumber() for pad in custom} != {"1", "75"}:
            findings.append("J2 must contain the reviewed end unions and logical GND anchors")
        unnumbered = [pad for pad in j2.Pads() if not pad.GetNumber()]
        if unnumbered:
            findings.append(f"J2 contains {len(unnumbered)} unnumbered pads")
        paste_graphics = [
            item for item in j2.GraphicalItems()
            if item.GetLayer() == pcbnew.F_Paste
            and item.GetShape() == pcbnew.SHAPE_T_RECT
        ]
        paste_sizes = []
        for item in paste_graphics:
            box = item.GetBoundingBox()
            dimensions = sorted((mm(box.GetWidth()), mm(box.GetHeight())))
            paste_sizes.append(tuple(round(value, 3) for value in dimensions))
        paste_sizes.sort()
        if paste_sizes != [
            (0.3, 1.55), (0.3, 1.55), (0.3, 1.55), (0.3, 1.55),
            (1.2, 2.75), (1.2, 2.75),
        ]:
            findings.append(f"J2 end paste graphics differ from vendor geometry: {paste_sizes}")
        for pad in custom:
            if set(pad.GetLayerSet().Seq()) != {pcbnew.F_Cu, pcbnew.F_Mask}:
                findings.append(f"J2 union pad {pad.GetNumber()} must be copper plus mask")
            margin = mm(pad.GetLocalSolderMaskMargin())
            if not math.isclose(margin, J2_MASK_MARGIN_MM, abs_tol=0.0005):
                findings.append(f"J2 union pad {pad.GetNumber()} mask margin is {margin:.3f} mm")
        anchors = {
            pad.GetNumber(): pad
            for pad in smd_pads
            if pad.GetNumber() in {"3", "73"}
        }
        if set(anchors) != {"3", "73"}:
            findings.append("J2 logical GND anchors 3/73 are missing")
        for number, pad in anchors.items():
            if set(pad.GetLayerSet().Seq()) != {pcbnew.F_Cu}:
                findings.append(f"J2 logical anchor {number} must be F.Cu-only inside the union")
            size = (round(mm(pad.GetSize().x), 3), round(mm(pad.GetSize().y), 3))
            if size != (0.1, 0.1) or net_of(pad) != "GND":
                findings.append(f"J2 logical anchor {number} differs from the reviewed GND anchor")

    for reference in ("CCOMP1", "RCOMP1"):
        footprint = board.FindFootprintByReference(reference)
        if footprint is None:
            findings.append(f"{reference} is missing")
            continue
        for pad in footprint.Pads():
            margin = mm(pad.GetLocalSolderMaskMargin())
            if not math.isclose(margin, COMP_MASK_MARGIN_MM, abs_tol=0.0005):
                findings.append(f"{reference} pad {pad.GetNumber()} mask margin is {margin:.3f} mm")

    power_y = {5.0, 5.5, 6.0, 22.5, 23.0}
    merged_power = []
    for item in board.Tracks():
        if isinstance(item, pcbnew.PCB_VIA) or net_of(item) != "+3V3":
            continue
        ends = list(endpoints(item))
        if len(ends) == 2 and {ends[0][0], ends[1][0]} == {29.1249, 31.5} and ends[0][1] == ends[1][1] in power_y:
            merged_power.append(item)
    if len(merged_power) != 5:
        findings.append(f"Found {len(merged_power)} J2 +3V3 merge segments, expected 5")
    for item in merged_power:
        if not math.isclose(mm(item.GetWidth()), 0.30, abs_tol=0.001):
            findings.append("A J2 +3V3 fanout is not 0.30 mm")

    prohibited_vias = {
        (2.4, 4.0), (5.9, 17.3), (23.0, 24.0), (4.4, 15.4),
        (11.0, 13.765), (11.3, 13.765), (23.6, 24.0)
    }
    required_vias = {
        (2.2, 4.0), (6.15, 17.15), (24.2, 24.0), (3.93, 15.035), (11.5, 13.765)
    }
    all_vias = {location(item) for item in board.Tracks() if isinstance(item, pcbnew.PCB_VIA)}
    if all_vias & prohibited_vias:
        findings.append(f"Pad-overlapping vias remain at {sorted(all_vias & prohibited_vias)}")
    if not required_vias <= all_vias:
        findings.append(f"Moved via pattern is incomplete: {sorted(required_vias - all_vias)}")

    # Hole-to-pad spacing in board coordinates; 0.15 mm minimum is the
    # documented JLC-DFM good threshold, not a tolerance on electrical nets.
    for ref, number, via_xy, net in (
        ("L1", "2", (14.2, 5.4), "+3V3"),
        ("CIN1", "1", (1.95, 19.2), "+12V"),
        ("CIN2", "1", (1.95, 19.2), "+12V"),
    ):
        fp = board.FindFootprintByReference(ref)
        pad = fp.FindPadByNumber(number) if fp else None
        vias = [v for v in board.Tracks() if isinstance(v, pcbnew.PCB_VIA)
                and location(v) == via_xy and net_of(v) == net]
        if pad is None or len(vias) != 1:
            findings.append(f"{ref}.{number}: expected relocated {net} via {via_xy} or pad missing")
            continue
        box = pad.GetBoundingBox()
        x, y = via_xy
        dx = max(mm(box.GetLeft()) - x, 0, x - mm(box.GetRight()))
        dy = max(mm(box.GetTop()) - y, 0, y - mm(box.GetBottom()))
        gap = math.hypot(dx, dy) - mm(vias[0].GetDrillValue()) / 2
        if gap < 0.15 - 0.001:
            findings.append(f"{ref}.{number}: via drill-to-pad gap {gap:.4f} mm below 0.15 mm")

    u1 = board.FindFootprintByReference("U1")
    if u1 is None or u1.FindPadByNumber("9") is None:
        findings.append("U1 exposed pad is missing")
    else:
        ep = u1.FindPadByNumber("9")
        for item in board.Tracks():
            if isinstance(item, pcbnew.PCB_VIA) and ep.GetBoundingBox().Contains(item.GetPosition()):
                findings.append(f"Ordinary via at {location(item)} remains inside U1 exposed pad")
        actual = {
            location(item) for item in board.Tracks()
            if isinstance(item, pcbnew.PCB_VIA)
            and net_of(item) == "GND"
            and location(item) in U1_EXTERNAL_THERMAL_VIAS
        }
        if actual != U1_EXTERNAL_THERMAL_VIAS:
            findings.append("U1 external thermal-via pattern differs from the DFM-reviewed pattern")

    print("# JLC DFM Constraint Audit\n")
    print(f"Board: `{board_path.name}`\n")
    if findings:
        print(f"Result: **FAIL** ({len(findings)} findings)\n")
        for finding in findings:
            print(f"- {finding}")
        raise SystemExit(1)
    print(
        f"Result: **PASS**. The PCB retains {CONTROLLED_WIDTH_MM:.4f} mm controlled-impedance runs, "
        "uses no high-speed escape below 0.105 mm, represents each J2 end GND group "
        "as one copper/mask object with separate vendor-sized paste graphics, preserves "
        "logical pin anchors, removes the reviewed same-net copper/mask slivers, and keeps "
        "ordinary vias outside U1's exposed solder land, and removes the eight reviewed "
        "pre-round5 acute vertices, checks H7 drill clearance, J2 +3V3 bridge overlap, "
        "and relocated L1/CIN1/CIN2 via-drill clearance. Online JLC DFM remains "
        "the release authority for the generated Gerber hash."
    )


if __name__ == "__main__":
    main()
