#!/usr/bin/env python3
"""Apply evidence-backed JLC DFM corrections to the production PCB.

This script preserves the vendor land dimensions and the JLC impedance-calculator
geometry.  It only removes DFM-danger features observed in task DFMP2608250172.
"""

from pathlib import Path
import argparse
import sys

KICAD_SITE = Path(
    "/Applications/KiCad/KiCad.app/Contents/Frameworks/"
    "Python.framework/Versions/3.9/lib/python3.9/site-packages"
)
sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402
from kicad_net_names import find_net, net_of


HIGH_SPEED_NETS = {
    "PER0_P", "PER0_N", "PER1_P", "PER1_N", "PER2_P", "PER2_N",
    "PER3_P", "PER3_N", "PET0_P", "PET0_N", "PET1_P", "PET1_N",
    "PET2_P", "PET2_N", "PET3_P", "PET3_N", "REFCLK_P", "REFCLK_N",
}
# JLC04161H-3313: 85 ohm @ 6 mil pair gap on the JLC impedance calculator.
# Defined for traceability; this script only widens narrow escapes below
# MIN_DFM_ESCAPE_WIDTH_MM, it does not resize controlled-impedance runs.
IMPEDANCE_WIDTH_MM = 0.1575
# JLC DFM marks exactly 0.100 mm as danger.  The 0.105 mm escape width is the
# smallest value that also preserves the existing 0.127 mm KiCad clearance in
# the connector reorder area.  It is only for short uncoupled escapes.
MIN_DFM_ESCAPE_WIDTH_MM = 0.105
J2_MASK_MARGIN_MM = 0.020


def mm(value):
    return pcbnew.FromMM(value)


def point(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def xy(item):
    pos = item.GetPosition()
    return (round(pcbnew.ToMM(pos.x), 4), round(pcbnew.ToMM(pos.y), 4))


def find_footprint(board, reference):
    for footprint in board.GetFootprints():
        if footprint.GetReference() == reference:
            return footprint
    raise RuntimeError(f"Missing footprint {reference}")


def move_via(board, old, new, diameter=None, drill=None):
    for item in board.GetTracks():
        if isinstance(item, pcbnew.PCB_VIA) and xy(item) == old:
            for track in board.GetTracks():
                if isinstance(track, pcbnew.PCB_VIA):
                    continue
                start = (round(pcbnew.ToMM(track.GetStart().x), 4), round(pcbnew.ToMM(track.GetStart().y), 4))
                end = (round(pcbnew.ToMM(track.GetEnd().x), 4), round(pcbnew.ToMM(track.GetEnd().y), 4))
                if start == old:
                    track.SetStart(point(*new))
                if end == old:
                    track.SetEnd(point(*new))
            item.SetPosition(point(*new))
            if diameter is not None:
                item.SetWidth(mm(diameter))
            if drill is not None:
                item.SetDrill(mm(drill))
            return
    raise RuntimeError(f"Missing via at {old}")


def delete_via_and_retarget(board, old, target):
    victim = None
    for item in board.GetTracks():
        if isinstance(item, pcbnew.PCB_VIA) and xy(item) == old:
            victim = item
            break
    if victim is None:
        raise RuntimeError(f"Missing via at {old}")
    for track in board.GetTracks():
        if isinstance(track, pcbnew.PCB_VIA):
            continue
        start = (round(pcbnew.ToMM(track.GetStart().x), 4), round(pcbnew.ToMM(track.GetStart().y), 4))
        end = (round(pcbnew.ToMM(track.GetEnd().x), 4), round(pcbnew.ToMM(track.GetEnd().y), 4))
        if start == old:
            track.SetStart(point(*target))
        if end == old:
            track.SetEnd(point(*target))
    board.Delete(victim)


def track_matches(track, start, end, net_name):
    if isinstance(track, pcbnew.PCB_VIA) or net_of(track) != net_name:
        return False
    a = (round(pcbnew.ToMM(track.GetStart().x), 4), round(pcbnew.ToMM(track.GetStart().y), 4))
    b = (round(pcbnew.ToMM(track.GetEnd().x), 4), round(pcbnew.ToMM(track.GetEnd().y), 4))
    return {a, b} == {start, end}


def add_track_once(board, start, end, width, layer, net_name):
    for item in board.GetTracks():
        if track_matches(item, start, end, net_name):
            item.SetWidth(mm(width))
            return
    net = find_net(board, net_name)
    if net is None:
        raise RuntimeError(f"Missing net {net_name}")
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(mm(width))
    track.SetLayer(layer)
    track.SetNet(net)
    board.Add(track)


def apply(board):
    widened_high_speed = 0
    for item in board.GetTracks():
        if isinstance(item, pcbnew.PCB_VIA):
            continue
        if net_of(item) in HIGH_SPEED_NETS and pcbnew.ToMM(item.GetWidth()) < MIN_DFM_ESCAPE_WIDTH_MM - 0.0005:
            item.SetWidth(mm(MIN_DFM_ESCAPE_WIDTH_MM))
            widened_high_speed += 1

    merged_power = 0
    power_y = {5.0, 5.5, 6.0, 22.5, 23.0}
    for item in board.GetTracks():
        if isinstance(item, pcbnew.PCB_VIA) or net_of(item) != "+3V3":
            continue
        start = (round(pcbnew.ToMM(item.GetStart().x), 4), round(pcbnew.ToMM(item.GetStart().y), 4))
        end = (round(pcbnew.ToMM(item.GetEnd().x), 4), round(pcbnew.ToMM(item.GetEnd().y), 4))
        if {start[0], end[0]} == {29.1249, 31.5} and start[1] == end[1] and start[1] in power_y:
            item.SetWidth(mm(0.50))
            merged_power += 1

    j2 = find_footprint(board, "J2")
    adjusted_j2_pads = 0
    for pad in j2.Pads():
        if pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
            pad.SetLocalSolderMaskMargin(mm(J2_MASK_MARGIN_MM))
            adjusted_j2_pads += 1

    # The UMAX drawing fixes the adjacent contact/nail land dimensions.  Both
    # pairs are GND, so join their copper under mask while preserving paste lands.
    add_track_once(board, (21.5751, 23.2499), (22.35, 24.35), 0.20, pcbnew.F_Cu, "GND")
    add_track_once(board, (21.5751, 4.7498), (22.35, 3.65), 0.20, pcbnew.F_Cu, "GND")

    # Move U1 thermal vias outside the exposed paste land.  Short F.Cu necks
    # retain thermal conduction without via-in-pad solder wicking.
    thermal_moves = {
        (7.3, 13.9): (7.3, 12.6),
        (8.1, 13.9): (8.1, 12.6),
        (7.3, 14.9): (7.3, 16.2),
        (8.1, 14.9): (8.1, 16.2),
        (5.7, 18.0): (5.9, 17.3),
        (5.7, 20.4): (6.0, 20.4),
    }
    for old, new in thermal_moves.items():
        move_via(board, old, new)
    delete_via_and_retarget(board, (5.8, 16.9), (5.9, 17.3))

    for x in (7.3, 8.1):
        add_track_once(board, (x, 12.6), (x, 13.2), 0.40, pcbnew.F_Cu, "GND")
        add_track_once(board, (x, 15.6), (x, 16.2), 0.40, pcbnew.F_Cu, "GND")

    # The 5 um escape-width increase needs 2.5 um more room on each side.
    # 0.49 mm remains far above every JLC DFM copper-spacing threshold.
    for zone in board.Zones():
        if zone.GetZoneName() in {"J1_GND_TOP", "J1_GND_BOTTOM"}:
            zone.SetLocalClearance(mm(0.49))

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())

    return {
        "widened_high_speed": widened_high_speed,
        "merged_power_segments": merged_power,
        "adjusted_j2_pads": adjusted_j2_pads,
        "moved_or_merged_vias": len(thermal_moves) + 1,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    result = apply(board)
    pcbnew.SaveBoard(str(args.output.resolve()), board)
    print("PASS: applied JLC DFM constraints")
    for key, value in result.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
