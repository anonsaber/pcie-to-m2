#!/usr/bin/env python3
"""Re-route the RT8296A switch node (U1.3 -> L1.1) short and wide.

The original switch-node escape left U1.3 through the 0.7 mm slot between the
SOIC pin column and the exposed GND pad and then threaded a 0.30 mm track up
that slot (4.54 mm of the 9.76 mm path) before dropping to B.Cu.

That slot width is fixed by the RT8296A footprint itself, so the escape is
instead taken out of the *outer* end of pin 3: the +12V feed that used to run
down x = 3.4 is moved to x = 3.0, an off-pad via is dropped just outside the
pin, and the node is carried on B.Cu at 1.0 mm up to the existing transition
via beside L1.1.  Every segment of the new switch-node path is >= 0.8 mm wide.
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


# Switch-node geometry (mm).
VIA_A = (3.93, 15.035)          # off-pad F.Cu -> B.Cu transition, left of pin 3
VIA_A_DIAMETER = 0.60
VIA_A_DRILL = 0.30
STUB_WIDTH = 0.80               # short F.Cu link between pin 3 and VIA_A
TRUNK_WIDTH = 1.00              # B.Cu run from VIA_A to VIA_B
VIA_B = (6.50, 9.50)            # existing transition via beside L1.1
VIA_B_DIAMETER = 0.80
VIA_B_DRILL = 0.40
OUT_WIDTH = 1.00                # F.Cu from VIA_B into L1.1
BOOT_WIDTH = 0.80               # F.Cu from VIA_B to the bootstrap cap

# The visible outer end of pin 3 is at x = 4.4 (pad 1.4 wide centred on 5.1).
PIN3_OUTER_X = 4.40
STUB_START_X = 4.00             # keeps clear of the relocated +12V feed
STUB_END_X = PIN3_OUTER_X + 0.40
L1_SW_PAD = (8.175, 7.8)
CBOOT_SW_PAD = (5.0, 9.8)

# +12V input feed, moved left so the switch node can leave pin 3 on the outside.
OLD_12V = (
    ((3.4, 13.765), (3.4, 15.5)),
    ((5.1, 13.765), (3.4, 13.765)),
    ((3.4, 15.5), (1.95, 18.0)),
    ((3.4, 13.765), (2.0, 13.0)),
)
NEW_12V = (
    ((3.0, 13.765), (3.0, 15.5)),
    ((5.1, 13.765), (3.0, 13.765)),
    ((3.0, 15.5), (1.95, 18.0)),
    ((3.0, 13.765), (2.0, 13.0)),
)
WIDTH_12V = 0.80
WIDTH_12V_INNER = 0.25


def mm(value):
    return pcbnew.FromMM(value)


def point(xy):
    return pcbnew.VECTOR2I(mm(xy[0]), mm(xy[1]))


def close(a, b, tol=1e-4):
    return abs(a[0] - b[0]) < tol and abs(a[1] - b[1]) < tol


def track_points(track):
    return (
        (round(pcbnew.ToMM(track.GetStart().x), 4),
         round(pcbnew.ToMM(track.GetStart().y), 4)),
        (round(pcbnew.ToMM(track.GetEnd().x), 4),
         round(pcbnew.ToMM(track.GetEnd().y), 4)),
    )


def add_track(board, net, layer, start, end, width):
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(point(start))
    track.SetEnd(point(end))
    track.SetWidth(mm(width))
    track.SetLayer(layer)
    track.SetNet(net)
    board.Add(track)
    return track


def add_via(board, net, xy, diameter, drill):
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(point(xy))
    via.SetWidth(mm(diameter))
    via.SetDrill(mm(drill))
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    via.SetNet(net)
    board.Add(via)
    return via


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.board.resolve()))
    sw = find_net(board, "SW")
    rail = find_net(board, "+12V")
    if sw is None or rail is None:
        raise RuntimeError("board has no SW / +12V net")

    # Snapshot once; removing tracks while holding a live iterator upsets swig.
    tracks = list(board.GetTracks())
    by_pair = {
        frozenset(track_points(t)): t
        for t in tracks
        if not isinstance(t, pcbnew.PCB_VIA)
    }

    moves = [seg for seg in OLD_12V if frozenset(seg) in by_pair]
    if moves and len(moves) != len(OLD_12V):
        raise RuntimeError(
            f"+12V feed only partially present ({len(moves)}/{len(OLD_12V)})"
        )

    removed = 0
    drop = [t for t in tracks if t.GetNetCode() == sw.GetNetCode()]
    drop += [by_pair[frozenset(seg)] for seg in moves]
    for track in drop:
        board.Remove(track)
        removed += 1

    for start, end in NEW_12V:
        inner = close(start, (2.0, 13.0)) or close(end, (2.0, 13.0))
        add_track(board, rail, pcbnew.F_Cu, start, end,
                  WIDTH_12V_INNER if inner else WIDTH_12V)

    # Escape from pin 3 out to the left, drop to B.Cu immediately, then run the
    # switch node wide on the bottom layer until it can rejoin L1.1.
    add_track(board, sw, pcbnew.F_Cu, (STUB_START_X, VIA_A[1]),
              (STUB_END_X, VIA_A[1]), STUB_WIDTH)
    add_via(board, sw, VIA_A, VIA_A_DIAMETER, VIA_A_DRILL)
    add_track(board, sw, pcbnew.B_Cu, VIA_A, VIA_B, TRUNK_WIDTH)
    add_via(board, sw, VIA_B, VIA_B_DIAMETER, VIA_B_DRILL)
    add_track(board, sw, pcbnew.F_Cu, VIA_B, L1_SW_PAD, OUT_WIDTH)
    add_track(board, sw, pcbnew.F_Cu, VIA_B, CBOOT_SW_PAD, BOOT_WIDTH)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(args.board.resolve()), board)
    print(
        f"SW: removed {removed} item(s), rebuilt path with "
        f"min width {min(STUB_WIDTH, TRUNK_WIDTH, OUT_WIDTH, BOOT_WIDTH)} mm"
    )


if __name__ == "__main__":
    main()
