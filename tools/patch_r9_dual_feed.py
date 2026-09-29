#!/usr/bin/env python3
"""
R9-① In1.Cu second power feed path — TEXT-LEVEL patcher (no pcbnew round-trip).

Why text-level instead of pcbnew load/modify/save:
  A pcbnew round-trip of this board re-serialises ~6 footprints' `(attr smd)`
  position and re-orders U1's inner `fp_rect` (46 hunks / 64+ / 33- for 4
  new copper elements).  That churn is semantically inert but pollutes the
  board diff and muddies the Gerber-drift accounting.  These 4 elements are
  trivial S-expressions, so we insert them as text and get exactly 34 added
  lines, 0 deleted.

What is inserted (all net read from the board, never hardcoded):

  1. via  A  (25.100, 1.500)  F.Cu->B.Cu  size 0.6  drill 0.3
     -- sits on the existing F.Cu rail (17.05,1.5)->(31.5,1.5) w=0.8
  2. seg  trunk  (25.100, 1.500) -> (25.100, 22.950)  w=1.60  In1.Cu
  3. via  B  (25.100, 22.950)  F.Cu->B.Cu  size 0.6  drill 0.3
  4. seg  stub   (25.100, 22.950) -> (31.500, 22.950)  w=0.60  F.Cu
     -- lands on the existing F.Cu spine x=31.5 y[1.500,23.000] w=0.8

Geometry provenance (see tools/r9_clearance_check.py, r9_binding_scan.py,
r9_preflight_check.py for the full reproducible measurements):
  * x_c = 25.10  -- corridor midpoint; H7(+0.150) and the In1.Cu /+12V
    diagonal(+0.150) bind identically on both sides at this x.
  * w  = 1.60    -- plan §2.4 line 193 authorises "In1.Cu 主干需 >=1.6 mm";
                   2.00 mm is infeasible board-wide (see r9_binding_scan.py).
  * y_top = 22.950 -- capped by /PET3_P (PCIe TX diff pair) on B.Cu, which
                    carries a LOCAL 0.1270 mm clearance override.  Copper top
                    edge of /PET3_P is y=22.4339, so via B pad bottom edge
                    must be >= 22.5609 -> y >= 22.8609.  Chosen 22.950 gives
                    +0.216 mm actual.  (y=22.850 measured 0.1163 mm and
                    failed DRC.)

Usage:  python3 tools/patch_r9_dual_feed.py
"""

import os
import re
import sys
import uuid

BOARD = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "..", "PCIe_to_M2.kicad_pcb")

# --- geometry -------------------------------------------------------------
X_T     = 25.10          # trunk centreline x
Y_BOT   = 1.500          # bottom rail y
Y_TOP   = 22.950         # stub y (= trunk top)
TRUNK_W = 1.60           # In1.Cu trunk width
STUB_W  = 0.60           # F.Cu stub width
X_SPINE = 31.500         # existing F.Cu spine x
VIA_SIZE, VIA_DRILL = 0.6, 0.3
LAY_TOP, LAY_BOT, LAY_TRUNK = "F.Cu", "B.Cu", "In1.Cu"

# Anchors that must already exist on the board (read, never assumed).
BOTTOM_RAIL = (17.05, 1.5, 31.5, 1.5, 0.8)     # F.Cu, expected net /+3V3
SPINE       = (31.5, 1.5, 31.5, 23.0, 0.8)     # F.Cu, expected net /+3V3

# The board-level marker is the LAST occurrence: footprints also end with
# `(embedded_fonts no)` (28 total), but only the board's is followed by the
# top-level closing paren.  Anchoring on both makes the match unique.
INSERT_ANCHOR = "\t(embedded_fonts no)\n)\n"
INSERT_POS = -1      # last occurrence
SEG_RE = re.compile(
    r'\t\(segment\n'
    r'\t\t\(start ([\d.]+) ([\d.]+)\)\n'
    r'\t\t\(end ([\d.]+) ([\d.]+)\)\n'
    r'\t\t\(width ([\d.]+)\)\n'
    r'\t\t\(layer "([^"]+)"\)\n'
    r'\t\t\(net "([^"]+)"\)'
)
VIA_RE = re.compile(
    r'\t\(via\n'
    r'\t\t\(at ([\d.]+) ([\d.]+)\)\n'
    r'\t\t\(size ([\d.]+)\)\n'
    r'\t\t\(drill ([\d.]+)\)\n'
    r'\t\t\(layers "([^"]+)" "([^"]+)"\)\n'
    r'\t\t\(net "([^"]+)"\)'
)


def f(n):
    """Render a coordinate the way pcbnew does (strip trailing zeros).
    Accepts str or float so regex-match strings can be passed directly."""
    s = ("%.6f" % float(n)).rstrip("0").rstrip(".")
    return s if s else "0"


def seg_block(x0, y0, x1, y1, w, layer, net, uid):
    return (
        "\t(segment\n"
        "\t\t(start %s %s)\n"
        "\t\t(end %s %s)\n"
        "\t\t(width %s)\n"
        "\t\t(layer \"%s\")\n"
        "\t\t(net \"%s\")\n"
        "\t\t(uuid \"%s\")\n"
        "\t)\n" % (f(x0), f(y0), f(x1), f(y1), f(w), layer, net, uid)
    )


def via_block(x, y, size, drill, top, bot, net, uid):
    return (
        "\t(via\n"
        "\t\t(at %s %s)\n"
        "\t\t(size %s)\n"
        "\t\t(drill %s)\n"
        "\t\t(layers \"%s\" \"%s\")\n"
        "\t\t(net \"%s\")\n"
        "\t\t(uuid \"%s\")\n"
        "\t)\n" % (f(x), f(y), f(size), f(drill), top, bot, net, uid)
    )


def die(msg):
    print("  ABORT: " + msg)
    sys.exit(1)


def main():
    path = os.path.normpath(BOARD)
    txt = open(path, encoding="utf-8").read()

    pre_seg = len(SEG_RE.findall(txt))
    pre_via = len(VIA_RE.findall(txt))

    # ---- idempotency guard --------------------------------------------
    new_pts = {(X_T, Y_BOT), (X_T, Y_TOP)}
    for x, y, sz, dr, lo, hi, net in VIA_RE.findall(txt):
        if (float(x), float(y)) in new_pts:
            die("via already present at (%s, %s) - board looks already patched"
                % (f(float(x)), f(float(y))))
    for x0, y0, x1, y1, w, lay, net in SEG_RE.findall(txt):
        xs = {(float(x0), float(y0)), (float(x1), float(y1))}
        if xs & new_pts:
            die("segment already present from/to (%s, %s) - board looks "
                "already patched" % (f(X_T), f(Y_BOT)))

    # ---- read the net name from the board (do not guess) -------------
    net, hits = None, 0
    for x0, y0, x1, y1, w, lay, n in SEG_RE.findall(txt):
        xs = {(float(x0), float(y0)), (float(x1), float(y1))}
        if xs == {(BOTTOM_RAIL[0], BOTTOM_RAIL[1]),
                  (BOTTOM_RAIL[2], BOTTOM_RAIL[3])} and lay == LAY_TOP \
                and abs(float(w) - BOTTOM_RAIL[4]) < 1e-9:
            hits += 1
            net = n
    if hits != 1:
        die("F.Cu bottom rail (%s,%s)->(%s,%s) w=%s found %d times"
            % (*BOTTOM_RAIL, hits))
    if net != "/+3V3":
        die("F.Cu bottom rail net is %r, expected /+3V3" % net)
    print("  net read from F.Cu bottom rail (17.05,1.5)->(31.5,1.5) w=0.8 : %s"
          % net)

    # ---- verify the stub lands on live copper ------------------------
    spine_ok = False
    for x0, y0, x1, y1, w, lay, n in SEG_RE.findall(txt):
        xs = {(float(x0), float(y0)), (float(x1), float(y1))}
        if xs == {(SPINE[0], SPINE[1]), (SPINE[2], SPINE[3])} \
                and lay == LAY_TOP and abs(float(w) - SPINE[4]) < 1e-9 \
                and n == net:
            spine_ok = True
    if not spine_ok:
        die("F.Cu spine x=%s y[%s,%s] w=%s net %s not found as one segment"
            % (f(X_SPINE), f(SPINE[1]), f(SPINE[3]), f(SPINE[4]), net))
    if not (SPINE[1] <= Y_TOP <= SPINE[3]):
        die("stub y=%s lies outside spine y[%s,%s]" % (f(Y_TOP), f(SPINE[1]),
                                                       f(SPINE[3])))
    print("  F.Cu spine x=%s y[%s,%s] w=%s net %s  -> stub tap y=%s lands "
          "on live copper" % (f(X_SPINE), f(SPINE[1]), f(SPINE[3]),
                              f(SPINE[4]), net, f(Y_TOP)))

    # ---- insertion anchor --------------------------------------------
    # Board-level marker: last `(embedded_fonts no)` + board closing paren.
    pos = txt.rfind(INSERT_ANCHOR)
    if pos < 0:
        die("insertion anchor not found: %r" % INSERT_ANCHOR)
    if txt[pos:].count(INSERT_ANCHOR) != 1:
        die("insertion anchor %r appears more than once after last match"
            % INSERT_ANCHOR)

    # ---- build the 4 blocks ------------------------------------------
    blocks = [
        via_block(X_T, Y_BOT, VIA_SIZE, VIA_DRILL, LAY_TOP, LAY_BOT, net,
                  str(uuid.uuid4())),
        seg_block(X_T, Y_BOT, X_T, Y_TOP, TRUNK_W, LAY_TRUNK, net,
                  str(uuid.uuid4())),
        via_block(X_T, Y_TOP, VIA_SIZE, VIA_DRILL, LAY_TOP, LAY_BOT, net,
                  str(uuid.uuid4())),
        seg_block(X_T, Y_TOP, X_SPINE, Y_TOP, STUB_W, LAY_TOP, net,
                  str(uuid.uuid4())),
    ]
    patched = (txt[:pos] + "".join(blocks) + txt[pos:])
    if patched == txt:
        die("replacement had no effect")
    open(path, "w", encoding="utf-8").write(patched)

    # ---- verify by re-reading ----------------------------------------
    txt2 = open(path, encoding="utf-8").read()
    post_seg = len(SEG_RE.findall(txt2))
    post_via = len(VIA_RE.findall(txt2))
    print("  segments : %d -> %d  (%+d)" % (pre_seg, post_seg,
                                            post_seg - pre_seg))
    print("  vias     : %d -> %d  (%+d)   # VIA_RE matches the 6-field form;"
          " the board has 2 pre-existing vias in another field order, so the"
          % (pre_via, post_via, post_via - pre_via))
    print("              absolute via count is +%d vs HEAD (grep '(via')"
          % (post_via - pre_via))
    if post_seg - pre_seg != 2 or post_via - pre_via != 2:
        die("expected +2 segments / +2 vias")

    print("  --- inserted elements (re-read from file) ---")
    for x0, y0, x1, y1, w, lay, n in SEG_RE.findall(txt2):
        xs = {(float(x0), float(y0)), (float(x1), float(y1))}
        if xs & new_pts:
            print("    seg   (%s,%s)->(%s,%s) w=%s %s %s"
                  % (f(x0), f(y0), f(x1), f(y1), f(w), lay, n))
    for x, y, sz, dr, lo, hi, n in VIA_RE.findall(txt2):
        if (float(x), float(y)) in new_pts:
            print("    via   (%s,%s) size=%s drill=%s layers %s-%s %s"
                  % (f(x), f(y), f(sz), f(dr), lo, hi, n))

    print("  --- pre-existing element count unchanged? ---")
    other_seg = post_seg - 2
    other_via = post_via - 2
    print("    untouched segments=%d  untouched vias=%d" % (other_seg, other_via))
    print("  --- layers written (lead: SetLayerPair is a no-op, verify) ---")
    for x, y, sz, dr, lo, hi, n in VIA_RE.findall(txt2):
        if (float(x), float(y)) in new_pts:
            ok = {lo, hi} == {"F.Cu", "B.Cu"}
            print("    via (%s,%s) -> (layers \"%s\" \"%s\")  %s"
                  % (f(x), f(y), lo, hi, "OK" if ok else "WRONG"))

    print()
    print("=" * 70)
    print("  PATCH RESULT: OK  (2 seg + 2 via inserted as text, 0 deletions)")
    print("=" * 70)


if __name__ == "__main__":
    main()
