#!/usr/bin/env python3
"""Increase clearance around three low-risk, non-high-speed fanout vias."""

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


def point(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))


def location(position):
    return (round(pcbnew.ToMM(position.x), 4), round(pcbnew.ToMM(position.y), 4))


def move_via_and_connected_tracks(board, old, new, expected_net):
    via = None
    connected = 0
    for item in board.GetTracks():
        if isinstance(item, pcbnew.PCB_VIA):
            if location(item.GetPosition()) == old:
                via = item
            continue
        if net_of(item) != expected_net:
            continue
        if location(item.GetStart()) == old:
            item.SetStart(point(*new))
            connected += 1
        if location(item.GetEnd()) == old:
            item.SetEnd(point(*new))
            connected += 1
    if via is None or net_of(via) != expected_net:
        raise RuntimeError(f"Missing {expected_net} via at {old}")
    if connected != 2:
        raise RuntimeError(f"Expected two {expected_net} tracks at {old}, found {connected}")
    via.SetPosition(point(*new))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    moves = (
        ((2.4, 4.0), (2.2, 4.0), "+12V"),
        ((11.3, 13.765), (11.5, 13.765), "EN"),
        ((5.9, 17.3), (6.0, 17.3), "GND"),
    )
    applied = 0
    for old, new, net in moves:
        existing = {
            location(item.GetPosition())
            for item in board.GetTracks()
            if isinstance(item, pcbnew.PCB_VIA)
        }
        if new in existing:
            continue
        move_via_and_connected_tracks(board, old, new, net)
        applied += 1
    if not applied:
        raise RuntimeError("JLC DFM round 4 has already been applied")
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())

    input_path = args.input.resolve()
    output_path = args.output.resolve()
    if input_path == output_path:
        temporary = output_path.with_suffix(".round4.tmp.kicad_pcb")
        pcbnew.SaveBoard(str(temporary), board)
        temporary.replace(output_path)
    else:
        pcbnew.SaveBoard(str(output_path), board)
    print(f"PASS: applied {applied} JLC DFM correction round 4 via moves")


if __name__ == "__main__":
    main()
