#!/usr/bin/env python3
"""Replace eight acute high-speed cusps with equal-length 45/90 degree turns."""

from pathlib import Path
import argparse
import math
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


# net, layer, start of long horizontal, acute vertex, fixed endpoint/via
#
# Coordinates below are the JLC04161H-3313 values: 0.1575 mm width, 6 mil
# gap, half-spacing 0.15495 mm. Measured from the 3313 regeneration, they
# differ from the 1080 values only in the vertex Y (the P/N side offset moves
# outward by 0.019 mm, so N-side F.Cu corners drop 0.019 and P-side B.Cu
# corners rise 0.019) and in the PER_N start X (the arc offset is recomputed
# to X.464182 from X.456333). The fixed endpoints are vias/pads and do not
# move. round5 verifies both old tracks and the equal-length solution, so a
# wrong value here fails loudly rather than corrupting the board.
ROUTES = (
    ("PER0_N", pcbnew.F_Cu, (15.464182, 30.645049), (36.0, 30.645049), (35.276, 30.3)),
    ("PER1_N", pcbnew.F_Cu, (16.464182, 29.14505), (34.0, 29.14505), (33.448999, 28.8)),
    ("PER2_N", pcbnew.F_Cu, (17.464182, 27.64505), (32.0, 27.64505), (31.527, 27.3)),
    ("PER3_N", pcbnew.F_Cu, (18.464182, 26.145049), (30.0, 26.145049), (29.574, 25.8)),
    ("REFCLK_P", pcbnew.B_Cu, (16.5, 7.65495), (33.0, 7.65495), (32.5, 8.0)),
    ("PET0_P", pcbnew.B_Cu, (19.2, 13.45495), (37.0, 13.45495), (36.5, 13.8)),
    ("PET1_P", pcbnew.B_Cu, (16.5, 16.45495), (41.0, 16.45495), (40.5, 16.8)),
    ("PET2_P", pcbnew.B_Cu, (16.5, 19.45495), (45.0, 19.45495), (44.5, 19.8)),
)


def point(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))


def location(position):
    return (round(pcbnew.ToMM(position.x), 6), round(pcbnew.ToMM(position.y), 6))


def same_segment(track, first, second):
    endpoints = (location(track.GetStart()), location(track.GetEnd()))

    def close(actual, expected):
        return math.dist(actual, expected) <= 0.002

    return (close(endpoints[0], first) and close(endpoints[1], second)) or (
        close(endpoints[0], second) and close(endpoints[1], first)
    )


def replace_cusp(board, net, layer, start, vertex, end, epsilon):
    old_tracks = []
    for track in board.GetTracks():
        if isinstance(track, pcbnew.PCB_VIA):
            continue
        if net_of(track) != net or track.GetLayer() != layer:
            continue
        if same_segment(track, start, vertex) or same_segment(track, vertex, end):
            old_tracks.append(track)
    if len(old_tracks) != 2:
        raise RuntimeError(f"Expected two old {net} cusp tracks, found {len(old_tracks)}")

    horizontal = next(track for track in old_tracks if same_segment(track, start, vertex))
    width = horizontal.GetWidth()
    netinfo = horizontal.GetNet()
    old_length = math.dist(start, vertex) + math.dist(vertex, end)
    dx = end[0] - start[0]
    signed_dy = end[1] - start[1]
    direction = 1.0 if signed_dy > 0 else -1.0
    dy = abs(signed_dy)

    # East -> diagonal toward end Y -> diagonal back -> diagonal toward end.
    # This replaces one acute reversal with 45/90/90 degree turns.  Solving the
    # displacement and length equations keeps the copper length unchanged.
    l0 = dx - dy + epsilon
    diagonal_total = old_length - l0
    l1 = (diagonal_total + math.sqrt(2.0) * (dx - l0)) / 2.0
    l3 = (diagonal_total - math.sqrt(2.0) * dy) / 2.0
    l2 = diagonal_total - l1 - l3
    if min(l0, l1, l2, l3) <= 0:
        raise RuntimeError(f"Invalid smoothing geometry for {net}")

    component = 1.0 / math.sqrt(2.0)
    a = (start[0] + l0, start[1])
    b = (a[0] + l1 * component, a[1] + direction * l1 * component)
    c = (b[0] - l2 * component, b[1] + direction * l2 * component)
    calculated_end = (
        c[0] - l3 * component,
        c[1] - direction * l3 * component,
    )
    if math.dist(calculated_end, end) > 1e-6:
        raise RuntimeError(f"Endpoint solution failed for {net}: {calculated_end} != {end}")

    for track in old_tracks:
        board.Remove(track)
    points = (start, a, b, c, end)
    for first, second in zip(points, points[1:]):
        track = pcbnew.PCB_TRACK(board)
        track.SetStart(point(*first))
        track.SetEnd(point(*second))
        track.SetWidth(width)
        track.SetLayer(layer)
        track.SetNet(netinfo)
        board.Add(track)

    new_length = sum(math.dist(first, second) for first, second in zip(points, points[1:]))
    if abs(new_length - old_length) > 1e-6:
        raise RuntimeError(f"Length changed for {net}: {old_length} -> {new_length}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--epsilon", type=float, default=0.30)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    for route in ROUTES:
        replace_cusp(board, *route, args.epsilon)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(args.output.resolve()), board)
    print(f"PASS: replaced {len(ROUTES)} acute cusps with equal-length turns")


if __name__ == "__main__":
    main()
