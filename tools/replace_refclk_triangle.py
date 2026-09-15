#!/usr/bin/env python3
"""Replace the deep REFCLK_P triangle with shallow straight tuning bumps."""

from pathlib import Path
import argparse
import math
import sys

KICAD_SITE = Path(
    "/Applications/KiCad/KiCad.app/Contents/Frameworks/"
    "Python.framework/Versions/3.9/lib/python3.9/site-packages"
)
sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402
from kicad_net_names import find_net, net_of


def point(x_mm, y_mm):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x_mm), pcbnew.FromMM(y_mm))


def add_track(board, net, start, end):
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(0.1575))  # JLC04161H-3313 85 ohm @ 6 mil
    track.SetLayer(pcbnew.F_Cu)
    track.SetNet(net)
    board.Add(track)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    net = find_net(board, "REFCLK_P")
    if net is None:
        raise RuntimeError("Missing REFCLK_P net")

    for item in list(board.Tracks()):
        if (
            not isinstance(item, pcbnew.PCB_VIA)
            and net_of(item) == "REFCLK_P"
            and item.GetLayer() == pcbnew.F_Cu
        ):
            xs = (pcbnew.ToMM(item.GetStart().x), pcbnew.ToMM(item.GetEnd().x))
            if min(xs) >= 52.0 - 1e-4 and max(xs) <= 62.693666 + 1e-4:
                board.Delete(item)

    baseline_y = 23.935999
    start_x = 52.0
    end_x = 62.693666
    extra_length = 1.790
    bump_count = 4
    flat_length = 0.50
    gap_length = 0.40
    amplitude = extra_length / (2 * bump_count * (math.sqrt(2) - 1))

    cursor = start_x
    for index in range(bump_count):
        points = (
            (cursor, baseline_y),
            (cursor + amplitude, baseline_y + amplitude),
            (cursor + amplitude + flat_length, baseline_y + amplitude),
            (cursor + 2 * amplitude + flat_length, baseline_y),
        )
        for first, second in zip(points, points[1:]):
            add_track(board, net, first, second)
        cursor = points[-1][0]
        if index != bump_count - 1:
            add_track(
                board,
                net,
                (cursor, baseline_y),
                (cursor + gap_length, baseline_y),
            )
            cursor += gap_length
    add_track(board, net, (cursor, baseline_y), (end_x, baseline_y))

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
