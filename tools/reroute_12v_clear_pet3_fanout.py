#!/usr/bin/env python3
"""Relocate the In1.Cu +12V east loop so it clears the PET3 F.Cu fan-out.

Background
----------
tools/audit_reference_continuity.py flagged four findings where the In1.Cu +12V
rail was the nearest reference-plane copper under the F.Cu PET3 fan-out:

    In1.Cu +12V (79.25,25.25)->(74.75,20.75)  vs  F.Cu PET3_P/PET3_N   centerline 0.000
    In1.Cu +12V (77.75,33.25)->(79.25,31.75)  vs  F.Cu PET3_N          centerline 0.672

The +12V rail has to round the east end of the F.Cu PCIe corridor (PET2/PET3
east boundary x ~ 77.65) and the PET3 fan-out climbs to J1 through the very
same vertical channel, so the old 45-degree diagonal unavoidably sat directly
under the pair.

A three-option evaluation (docs/design/REFERENCE_PLANE_CONTINUITY_EVALUATION.md)
compared (1) relocating the +12V rail, (2) re-routing the PER3+PET3 fan-out and
(3) recording a conditional accepted risk.  Option 1 was chosen and approved:
it touches a single power net, leaves every PCIe lane length (and therefore
skew) unchanged, and restores a continuous GND reference under the fan-out.

Change
------
The old diagonal is replaced by an L route that passes *below* the fan-out
(lowest F.Cu feature is the PET3_N via at (77.65,20.5), radius 0.3 mm) and then
climbs the existing x=79.25 channel:

    old: (74.75,20.75)->(46.00,20.75)                 westbound rail (shortened)
         (74.75,20.75)->(79.25,25.25)                 45-degree diagonal (removed)
         (79.25,25.25)->(79.25,31.75)                 vertical
         (79.25,31.75)->(77.75,33.25)                 top corner
    new: (46.00,20.75)->(73.50,20.75)                 westbound rail
         (73.50,20.75)->(74.75,19.50)                 45-degree jog down
         (74.75,19.50)->(79.25,19.50)                 pass under the fan-out
         (79.25,19.50)->(79.25,31.75)                 vertical (extended down)
         (79.25,31.75)->(79.25,33.25)                 right angle (was a diagonal)
         (79.25,33.25)->(77.75,33.25)                 join the existing top run

Clearance to the lowest F.Cu fan-out via is 1.00 mm (required 0.90 mm).  The
45-degree jog clears the PET2 F.Cu corridor by >1.4 mm.  No via, hole or
network definition changes; only In1.Cu +12V copper moves.

Idempotent: re-running on an already-relocated board is a no-op.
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from route_high_speed_pairs import restore_prepreg_dielectrics  # noqa: E402
from kicad_net_names import find_net, net_of

NET_NAME = "+12V"
LAYER = pcbnew.In1_Cu
WIDTH_MM = 0.80
TOL = 0.002

# (start, end) in mm; orientation does not matter.
OLD_SEGMENTS = (
    ((74.75, 20.75), (46.00, 20.75)),
    ((79.25, 25.25), (74.75, 20.75)),
    ((79.25, 31.75), (79.25, 25.25)),
    ((77.75, 33.25), (79.25, 31.75)),
)

NEW_SEGMENTS = (
    ((46.00, 20.75), (73.50, 20.75)),
    ((73.50, 20.75), (74.75, 19.50)),
    ((74.75, 19.50), (79.25, 19.50)),
    ((79.25, 19.50), (79.25, 31.75)),
    ((79.25, 31.75), (79.25, 33.25)),
    ((79.25, 33.25), (77.75, 33.25)),
)


def point(x_mm, y_mm):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x_mm), pcbnew.FromMM(y_mm))


def endpoints(item):
    return (
        (pcbnew.ToMM(item.GetStart().x), pcbnew.ToMM(item.GetStart().y)),
        (pcbnew.ToMM(item.GetEnd().x), pcbnew.ToMM(item.GetEnd().y)),
    )


def same_endpoint(a, b):
    return abs(a[0] - b[0]) <= TOL and abs(a[1] - b[1]) <= TOL


def matches(seg, spec):
    a, b = seg
    s, e = spec
    return (same_endpoint(a, s) and same_endpoint(b, e)) or (
        same_endpoint(a, e) and same_endpoint(b, s)
    )


def add_track(board, net, start, end):
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(*start))
    track.SetEnd(point(*end))
    track.SetWidth(pcbnew.FromMM(WIDTH_MM))
    track.SetLayer(LAYER)
    track.SetNet(net)
    board.Add(track)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="report what would change without writing the board",
    )
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    net = find_net(board, NET_NAME)
    if net is None:
        raise RuntimeError(f"Missing {NET_NAME} net")

    rail = [
        item
        for item in board.Tracks()
        if not isinstance(item, pcbnew.PCB_VIA)
        and net_of(item) == NET_NAME
        and item.GetLayer() == LAYER
        and abs(pcbnew.ToMM(item.GetWidth()) - WIDTH_MM) <= TOL
    ]

    old_hits, new_hits = [], []
    to_delete = []
    for item in rail:
        seg = endpoints(item)
        if any(matches(seg, spec) for spec in OLD_SEGMENTS):
            to_delete.append(item)
            old_hits.append(seg)
        if any(matches(seg, spec) for spec in NEW_SEGMENTS):
            new_hits.append(seg)

    if not to_delete:
        if len(new_hits) == len(NEW_SEGMENTS):
            print(f"Already relocated ({len(new_hits)} segments present); nothing to do.")
            return
        raise RuntimeError(
            "Expected the old +12V east loop, found none; board geometry changed. "
            f"matched old={old_hits} new={new_hits}"
        )

    if len(to_delete) != len(OLD_SEGMENTS):
        raise RuntimeError(
            f"Expected {len(OLD_SEGMENTS)} old segments, matched {len(to_delete)}: "
            f"{old_hits}"
        )

    print(f"Removing {len(to_delete)} old In1.Cu +12V segments:")
    for seg in old_hits:
        print(f"  {seg[0]} -> {seg[1]}")

    if args.dry_run:
        print("Dry run: would add:")
        for spec in NEW_SEGMENTS:
            print(f"  {spec[0]} -> {spec[1]}")
        return

    for item in to_delete:
        board.Remove(item)
    for start, end in NEW_SEGMENTS:
        add_track(board, net, start, end)
    print(f"Added {len(NEW_SEGMENTS)} new In1.Cu +12V segments.")

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)
    restore_prepreg_dielectrics(args.output.resolve())
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
