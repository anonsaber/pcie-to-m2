#!/usr/bin/env python3
"""Apply the second evidence-driven correction round from JLC task 0193."""

from pathlib import Path
import argparse
import os
import sys

KICAD_PYTHON = Path(
    "/Applications/KiCad/KiCad.app/Contents/Frameworks/"
    "Python.framework/Versions/3.9/bin/python3.9"
)
KICAD_SITE = Path(
    "/Applications/KiCad/KiCad.app/Contents/Frameworks/"
    "Python.framework/Versions/3.9/lib/python3.9/site-packages"
)
if os.environ.get("PCIE_M2_KICAD_PYTHON") != "1":
    env = dict(os.environ, PCIE_M2_KICAD_PYTHON="1")
    os.execve(str(KICAD_PYTHON), [str(KICAD_PYTHON), *sys.argv], env)
sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402
from kicad_net_names import find_net, net_of


LIBRARY_DIR = Path("libraries/Production.pretty")
J2_LIBRARY_NAME = "UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195"


def mm(value):
    return pcbnew.FromMM(value)


def point(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def xy(item):
    pos = item.GetPosition()
    return (round(pcbnew.ToMM(pos.x), 4), round(pcbnew.ToMM(pos.y), 4))


def layer_set(*layers):
    result = pcbnew.LSET()
    for layer in layers:
        result.AddLayer(layer)
    return result


def add_polygon(pad, points):
    polygon = pcbnew.VECTOR_VECTOR2I()
    for x, y in points:
        polygon.append(point(x, y))
    pad.AddPrimitivePoly(pcbnew.F_Cu, polygon, 0, True)


def add_union_pad(footprint, number, source_pad, net, shell_side):
    pad = pcbnew.PAD(footprint)
    pad.SetNumber(number)
    pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
    pad.SetShape(pcbnew.F_Cu, pcbnew.PAD_SHAPE_CUSTOM)
    pad.SetAnchorPadShape(pcbnew.F_Cu, pcbnew.PAD_SHAPE_RECT)
    pad.SetPosition(source_pad.GetPosition())
    pad.SetOrientation(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
    pad.SetSize(point(0.1, 0.1))
    pad.SetLayerSet(layer_set(pcbnew.F_Cu, pcbnew.F_Mask))
    pad.SetLocalSolderMaskMargin(mm(0.02))
    if net is not None:
        pad.SetNet(net)

    # Pin 1/75 recommended land: 1.55 x 0.30 mm after board rotation.
    add_polygon(pad, [(-0.15, -0.775), (0.15, -0.775), (0.15, 0.775), (-0.15, 0.775)])
    if shell_side == "lower":
        # Fitting nail 76: 1.20 x 2.75 mm, unioned with pin 1.
        add_polygon(
            pad,
            [(-2.4751, 0.1749), (0.2749, 0.1749), (0.2749, 1.3749), (-2.4751, 1.3749)],
        )
    else:
        # Fitting nail 77: mirrored union with pin 75.
        add_polygon(
            pad,
            [(-0.2752, 0.1749), (2.4748, 0.1749), (2.4748, 1.3749), (-0.2752, 1.3749)],
        )
    footprint.Add(pad)


def convert_j2(footprint):
    existing_custom = [
        pad for pad in footprint.Pads()
        if pad.GetShape() == pcbnew.PAD_SHAPE_CUSTOM and pad.GetNumber() in {"1", "75"}
    ]
    for pad in existing_custom:
        footprint.Delete(pad)

    source = {}
    source_nets = {}
    for number in ("1", "75", "76", "77"):
        candidates = [
            pad for pad in footprint.Pads()
            if pad.GetNumber() == number and pad.GetShape() != pcbnew.PAD_SHAPE_CUSTOM
        ]
        if len(candidates) != 1:
            raise RuntimeError(f"Expected one ordinary J2 pad {number}, found {len(candidates)}")
        source[number] = candidates[0]
        source_nets[number] = candidates[0].GetNet()
        candidates[0].SetLayerSet(layer_set(pcbnew.F_Paste))
        candidates[0].SetLocalSolderMaskMargin(mm(0.02))
        candidates[0].SetNetCode(0)

    add_union_pad(footprint, "1", source["1"], source_nets["1"], "lower")
    add_union_pad(footprint, "75", source["75"], source_nets["75"], "upper")


def move_via(board, old, new):
    target = None
    for item in board.GetTracks():
        if isinstance(item, pcbnew.PCB_VIA) and xy(item) == old:
            target = item
            break
    if target is None:
        raise RuntimeError(f"Missing via at {old}")
    for item in board.GetTracks():
        if isinstance(item, pcbnew.PCB_VIA):
            continue
        start = xy_position(item.GetStart())
        end = xy_position(item.GetEnd())
        if start == old:
            item.SetStart(point(*new))
        if end == old:
            item.SetEnd(point(*new))
    target.SetPosition(point(*new))


def add_track(board, start, end, width, layer, net_name):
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


def delete_track(board, start, end, net_name):
    target = frozenset((start, end))
    victims = []
    for item in board.GetTracks():
        if isinstance(item, pcbnew.PCB_VIA) or net_of(item) != net_name:
            continue
        if frozenset((xy_position(item.GetStart()), xy_position(item.GetEnd()))) == target:
            victims.append(item)
    if len(victims) != 1:
        raise RuntimeError(f"Expected one {net_name} track {start}->{end}, found {len(victims)}")
    board.Delete(victims[0])


def reroute_sw_via(board):
    delete_track(board, (5.1, 15.035), (4.4, 15.4), "SW")
    delete_track(board, (4.4, 15.4), (5.3, 13.8), "SW")
    delete_track(board, (5.3, 13.8), (5.3, 10.5), "SW")
    via = None
    for item in board.GetTracks():
        if isinstance(item, pcbnew.PCB_VIA) and xy(item) == (4.4, 15.4):
            via = item
            break
    if via is None:
        raise RuntimeError("Missing original SW via")
    via.SetPosition(point(6.1, 11.5))
    add_track(board, (5.1, 15.035), (6.1, 15.035), 0.30, pcbnew.F_Cu, "SW")
    add_track(board, (6.1, 15.035), (6.1, 11.5), 0.30, pcbnew.F_Cu, "SW")
    add_track(board, (6.1, 11.5), (5.3, 10.5), 1.00, pcbnew.B_Cu, "SW")


def xy_position(pos):
    return (round(pcbnew.ToMM(pos.x), 4), round(pcbnew.ToMM(pos.y), 4))


def remove_old_j2_bridges(board):
    endpoints = {
        frozenset(((21.5751, 23.2499), (22.35, 24.35))),
        frozenset(((21.5751, 4.7498), (22.35, 3.65))),
    }
    victims = []
    for item in board.GetTracks():
        if isinstance(item, pcbnew.PCB_VIA) or net_of(item) != "GND":
            continue
        pair = frozenset((xy_position(item.GetStart()), xy_position(item.GetEnd())))
        if pair in endpoints:
            victims.append(item)
    for item in victims:
        board.Delete(item)
    if len(victims) != 2:
        raise RuntimeError(f"Expected two old J2 bridge tracks, found {len(victims)}")


def apply_board(board):
    j2 = board.FindFootprintByReference("J2")
    if j2 is None:
        raise RuntimeError("J2 is missing")
    convert_j2(j2)
    # Keep the two short internal GND tracks.  They sit wholly inside the union
    # pad and give KiCad an explicit electrical path from the custom-pad anchor
    # to the fitting-nail portion without changing the plotted copper union.

    power_y = {5.0, 5.5, 6.0, 22.5, 23.0}
    adjusted_power = 0
    for item in board.GetTracks():
        if isinstance(item, pcbnew.PCB_VIA) or net_of(item) != "+3V3":
            continue
        start = xy_position(item.GetStart())
        end = xy_position(item.GetEnd())
        if {start[0], end[0]} == {29.1249, 31.5} and start[1] == end[1] and start[1] in power_y:
            item.SetWidth(mm(0.30))
            adjusted_power += 1
    if adjusted_power != 5:
        raise RuntimeError(f"Expected five J2 power fanouts, found {adjusted_power}")

    move_via(board, (23.0, 24.0), (23.6, 24.0))
    for item in board.GetTracks():
        if isinstance(item, pcbnew.PCB_VIA) or net_of(item) != "GND":
            continue
        pair = frozenset((xy_position(item.GetStart()), xy_position(item.GetEnd())))
        if pair == frozenset(((23.0, 4.25), (23.6, 24.0))):
            if xy_position(item.GetStart()) == (23.6, 24.0):
                item.SetStart(point(23.0, 24.0))
            else:
                item.SetEnd(point(23.0, 24.0))
            break
    else:
        raise RuntimeError("Missing moved J2 vertical GND bus")
    add_track(board, (23.0, 24.0), (23.6, 24.0), 0.25, pcbnew.F_Cu, "GND")
    reroute_sw_via(board)
    move_via(board, (11.0, 13.765), (11.3, 13.765))
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--update-library", action="store_true")
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    apply_board(board)
    pcbnew.SaveBoard(str(args.output.resolve()), board)

    if args.update_library:
        footprint = pcbnew.FootprintLoad(str(LIBRARY_DIR.resolve()), J2_LIBRARY_NAME)
        if footprint is None:
            raise RuntimeError("Cannot load the production J2 footprint")
        convert_j2(footprint)
        pcbnew.FootprintSave(str(LIBRARY_DIR.resolve()), footprint)

    print("PASS: applied JLC DFM correction round 2")


if __name__ == "__main__":
    main()
