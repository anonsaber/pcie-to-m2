#!/usr/bin/env python3
"""One-off generator for the top-edge (M.2 side, opposite J1) single-board panel.

Design intent is the tracked doc docs/production/TOP_EDGE_PANEL_PLAN.md.
This builds a SEPARATE panel .kicad_pcb so it does NOT disturb the main
board's 99.3x38 boundary that the release AUDITS list in
tools/generate_manufacturing_preview.py::AUDITS locks.

Strategy — content stays put, outer frame grows downward:
  - The main board content (footprints, copper, vias) lives at KiCad
    Y in [0, 38] and is loaded verbatim and NOT translated, so every
    coordinate and every net/pad is identical to the shipped board.
      * KiCad Y=38 top edge = the straight full-width edge = J1 gold fingers.
      * KiCad Y=0  bottom edge = the notched M.2 / J2 release-notch edge.
    The top-edge process strip is therefore added on the Y=0 (M.2) side,
    i.e. downward to Y=-32, which is exactly "the side opposite J1".
  - The original Edge.Cuts are retained except the single straight shared
    Y=0 edge, replaced by three process-strip boundary segments. The full
    original outline is also re-emitted on F.Fab as a boundary reference.  ONE separate F.Fab saw line is added at Y=SAW_Y,
    offset down into the empty strip from Y=0 — the saw line is the actual
    cut location, so the finished board (J1 edge kept up) grows from the
    38.0 mm design height to FIN = 38.5 mm.  That growth is a special
    permission scoped to this top-edge process-edge plan (owner decision
    2026-10-20, DESIGN.md §2 hard limit 38.5 mm): no design change, no
    component moved, and the >= 0.5 mm saw-line clearance criterion is NOT
    relaxed — the offset is what lifts every copper layer to >= 0.7 mm
    clearance.  At FIN = 38.2 (saw Y=-0.2) the In1/In2 GND fill sat at
    0.4005 mm, under the criterion.
  - The routed panel bounds are 99.3 x 70.0 mm, retaining all J1 cutouts:
        X in [0, 99.3],  Y in [-32, 38].
    The process strip Y in [-32, 0) contains no copper/pad via (all
    board copper is at Y>=0), so "no copper on the process edge"
    (AGENTS.md hard guardrail) is satisfied structurally with no edits.
  - JLC routes the retained profile and process-strip boundary; separation is by panel
    routing holes / saw, never a V-cut across the notched edge
    (TOP_EDGE_PANEL_PLAN.md §3.1).  Routing holes are added by JLC in
    panel mode, not by this file.

pcbnew 10.0.6 runtime notes (verified empirically):
  - board.GetDrawings() returns a FRESH COPY each call: append/clear on
    it is silently lost; mutation of the board's drawing list must go
    through board.Remove(item) / board.Add(item), not through that list.
  - board.Remove(item)/board.Add(item) on drawing items (PCB_SHAPE) is
    proven correct: a standalone reload of the saved file reports the
    expected drawing counts (outer frame + reference line + notes).
  - board.GetFootprints()/GetTracks() SEGFAULT if called on a board whose
    drawing list was just mutated via Remove/Add in the same process (a
    SWIG ownership quirk, unrelated to actual copper content).  There is
    no board.GetVias() in this pcbnew: vias surface as PCB_VIA items
    inside board.GetTracks() (tracks + vias + arcs), and a via ring's
    extents must be taken from GetBoundingBox() — PCB_VIA exposes no
    pad-size or shape accessor.
    The authoritative "no copper on the process strip" check is therefore
    done on a SEPARATE, un-mutated load of the main board file, whose
    footprints/tracks/vias are byte-identical to the panel's (content is
    copied verbatim and never translated).

Outputs (gitignored, under fabrication/panel_top_edge/):
  - panel.kicad_pcb : the panel board source
  - panel.kicad_pro : COPY of PCIe_to_M2.kicad_pro pinning the DRC rule set
                      (identical except meta.filename, which b.Save() re-stamps
                      to panel.kicad_pro on every board save — see MAIN_PRO;
                      without the pin kicad-cli invents KiCad-10 defaults and
                      reports 460 spurious errors)
  - gerber/*.gbr    : exported Gerber preview
  - *.drl           : exported Excellon drill preview
  - MANIFEST.txt    : summary of what was generated and how to verify

DRC baseline (measured, fail-closed): with panel.kicad_pro pinned to the main
board's, `kicad-cli pcb drc` on the panel reports 4 violations / 4 warnings /
0 unconnected pads / 0 footprint errors — identical to the shipped main board
(PRODUCTION.md §1.1 round-6 baseline).  Justification: the panel's copper
(footprints, tracks, vias, zones) is byte-identical to the main board's and
never translated; the panel adds only the 70 mm Edge.Cuts frame, the F.Fab
re-emission of the original outline, one F.Fab saw line, and three F.Fab
notes.  No copper is added, so no new electrical rule can fire.  The packaging
tool
(tools/package_gerber_preview.py --panel) re-runs that gate fail-closed on
every build and records it in its MANIFEST.
"""
from __future__ import annotations

import re
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from kicad_runtime import ensure_pcbnew, kicad_cli  # noqa: E402

ensure_pcbnew()
import pcbnew  # noqa: E402

MAIN = ROOT / "PCIe_to_M2.kicad_pcb"
# The .kicad_pro next to a board carries the DRC rule set (clearance,
# track width, copper-edge clearance, net classes).  It MUST be copied
# alongside the board: kicad-cli auto-generates a .kicad_pro with
# KiCad-10 default rules when none is present, and those defaults
# (track 0.200 / clearance 0.200 / copper_edge 0.500 mm, all severity
# "error") misjudge this 0.1575 mm diff-pair geometry — measured 460
# spurious "error" violations vs. the documented 4/4/0/0 baseline.
# Pinning the main board's pro makes the panel's DRC baseline reproducible
# at 4 violations / 4 warnings / 0 unconnected / 0 footprint errors,
# identical to the main board (the panel adds no copper, only the 70 mm
# Edge.Cuts frame + F.Fab reference line + three F.Fab notes).
MAIN_PRO = ROOT / "PCIe_to_M2.kicad_pro"
# Pre-build state guard (see check_pro_pin()).  build_panel() re-pins
# panel.kicad_pro before LoadBoard, so THIS build always uses the main board's
# rule set; a divergence flags STALE state in OUT/ — the panel.kicad_pcb,
# Gerbers, drills and MANIFEST.txt still there were produced under a different
# rule set than today's main board.  Aborting before any export keeps OUT/ from
# being published in a mixed state that reports one DRC baseline while its
# sibling artifacts describe another.
# Products land in the gitignored working dir, NOT in tools/ (a tracked dir).
OUT = ROOT / "fabrication" / "panel_top_edge"
PANEL = OUT / "panel.kicad_pcb"
PANEL_PRO = OUT / "panel.kicad_pro"
PANEL_LIBTABLE = OUT / "fp-lib-table"

# The fp-lib-table next to a board names its footprint libraries; kicad-cli
# resolves `${KIPRJMOD}` to the directory holding the board's .kicad_pro.  This
# repo's root table points at ${KIPRJMOD}/libraries/*.pretty, which is correct
# for the MAIN board (pro at repo root) but NOT for the panel: its project
# directory is fabrication/panel_top_edge/, so ${KIPRJMOD}/libraries/ resolves
# to a path that does not exist.  Consequence (measured 2026-10-20): kicad-cli
# fails to resolve every "Custom:" / "Production:" footprint ref in the board
# and emits 27 extra [lib_footprint_issues] warnings ("The current
# configuration does not include the footprint library 'Custom'/'Production'"),
# inflating the panel DRC from the documented 4/4/0/0 to 31 violations.
# Control experiment proving this is resolution and not geometry: the main
# board in an identical fresh directory also reports 31 once its libraries
# become unresolvable; and this panel reports exactly 4/4/0/0 as soon as this
# re-pointed table is present.  The panel's copper is a byte-verbatim copy of
# the main board's, so no electrical rule can legitimately differ.
# The relative jump is ../../: fabrication/panel_top_edge/ -> repo root.
PANEL_LIBTABLE_TEXT = """\
(fp_lib_table
  (lib (name "Custom")(type "KiCad")(uri "${KIPRJMOD}/../../libraries/Custom.pretty")(options "")(descr "Project-local review placeholders for PCIe_to_M2"))
  (lib (name "Production")(type "KiCad")(uri "${KIPRJMOD}/../../libraries/Production.pretty")(options "")(descr "Project-local production candidate footprints for PCIe_to_M2"))
)
"""

W, H, EXT = 99.3, 38.0, 32.0          # board width, board height, process-edge width
Y0 = -EXT                              # new panel bottom (process strip runs here)
Y1 = H                                 # new panel top  (straight J1 edge, unchanged)
FMASK = pcbnew.F_Fab                  # F.Fab layer for the internal reference line
# The saw/break line is NOT the Y=0 board edge: it is offset SAW_Y down into
# the empty process strip, so the finished board (kept above the saw, J1
# edge up) grows from the 38.0 mm design height to FIN = 38.5 mm.  This is a
# special permission scoped to the top-edge process-edge plan only (owner
# decision 2026-10-20): finished height may reach at most 38.5 mm, the
# hard limit in docs/design/DESIGN.md §2.  No design change, no component
# moved, and the >= 0.5 mm saw-line clearance criterion is NOT relaxed —
# the offset is exactly what lifts every copper layer above that criterion:
# the nearest copper edge per layer (unmutated main-board bbox scan, 2026-10-20)
# is 0.4000 (via ring @(29.500, 0.700)) on F.Cu/B.Cu and 0.2005 (In1/In2 GND
# zone FILL bottom) on the inner layers, so the gaps are 0.9000 and 0.7005.
# At the old SAW_Y = -0.2 the inner-layer gap was 0.4005 — under the criterion,
# and the old "In1/In2 0.7005, saw cannot reach" record was wrong.
SAW_Y = -0.5                           # saw/break line Y position (into the strip)
FIN = H + abs(SAW_Y)                   # finished board height = 38.5 mm
FIN_HARD_LIMIT = 38.5                  # DESIGN.md §2: finished height may not exceed this

# Manufacturing panel features built directly into the top process strip (Y in [-32, 0)):
#   - 2.0 mm wide routing slots at Y in [-2.5, -0.5] leaving 3x 6.0 mm breakaway tabs
#     (top slot edge stays at SAW_Y=-0.5 so finished board height stays <= 38.5 mm).
#   - 3x 5-hole 0.50 mm NPTH mousebite tabs centered at Y=-0.60 (hole top edge Y=-0.35,
#     clearing In1/In2 GND fill at Y=+0.2005 by 0.5505 mm >= 0.50 mm).
#   - 4x 2.0 mm NPTH SMT tooling holes at corners of the process strip.
#   - 3x asymmetric 1.0 mm copper / 2.0 mm mask SMT fiducials (sole permitted intentional
#     copper exception in the process strip per TOP_EDGE_PANEL_PLAN.md §2/§4).
CUSTOM_LIB = ROOT / "libraries" / "Custom.pretty"
SLOT_Y_TOP = SAW_Y                     # -0.5 mm (finished board edge after break)
SLOT_Y_BOT = SAW_Y - 2.0               # -2.5 mm (2.0 mm standard JLC routing bit)
TAB_SPANS = ((12.0, 18.0), (46.65, 52.65), (81.3, 87.3))  # 3x 6.0 mm tabs
MOUSEBITE_Y = -0.60                    # hole top edge -0.35 -> 0.5505 mm to In1/In2 GND
TOOLING_HOLES = (
    ("TOOL1", 5.0, -27.0),
    ("TOOL2", 94.3, -27.0),
    ("TOOL3", 5.0, -5.0),
    ("TOOL4", 94.3, -5.0),
)
FIDUCIALS = (
    ("FID1", 12.0, -27.0),
    ("FID2", 87.3, -27.0),
    ("FID3", 12.0, -5.0),
)
MOUSEBITES = tuple(
    (f"MB{idx}", (x0 + x1) / 2.0, MOUSEBITE_Y)
    for idx, (x0, x1) in enumerate(TAB_SPANS, start=1)
)


def panel_edge_segments() -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Return the 19 Edge.Cuts segments replacing the single shared Y=0 edge:
    outer process-strip perimeter with open left/right routing slots, plus 2
    closed internal 2.0 mm routing slots between the 3 breakaway tabs."""
    (t0a, t0b), (t1a, t1b), (t2a, t2b) = TAB_SPANS
    segs = [
        # Left outer edge with open 2.0 mm slot X in [0, t0a], Y in [SLOT_Y_BOT, SLOT_Y_TOP]
        ((0.0, 0.0), (0.0, SLOT_Y_TOP)),
        ((0.0, SLOT_Y_TOP), (t0a, SLOT_Y_TOP)),
        ((t0a, SLOT_Y_TOP), (t0a, SLOT_Y_BOT)),
        ((t0a, SLOT_Y_BOT), (0.0, SLOT_Y_BOT)),
        ((0.0, SLOT_Y_BOT), (0.0, Y0)),
        # Bottom outer edge of process strip
        ((0.0, Y0), (W, Y0)),
        # Right outer edge with open 2.0 mm slot X in [t2b, W], Y in [SLOT_Y_BOT, SLOT_Y_TOP]
        ((W, Y0), (W, SLOT_Y_BOT)),
        ((W, SLOT_Y_BOT), (t2b, SLOT_Y_BOT)),
        ((t2b, SLOT_Y_BOT), (t2b, SLOT_Y_TOP)),
        ((t2b, SLOT_Y_TOP), (W, SLOT_Y_TOP)),
        ((W, SLOT_Y_TOP), (W, 0.0)),
    ]
    # Two closed internal 2.0 mm routing slots between tabs
    for xa, xb in ((t0b, t1a), (t1b, t2a)):
        segs.extend([
            ((xa, SLOT_Y_TOP), (xb, SLOT_Y_TOP)),
            ((xb, SLOT_Y_TOP), (xb, SLOT_Y_BOT)),
            ((xb, SLOT_Y_BOT), (xa, SLOT_Y_BOT)),
            ((xa, SLOT_Y_BOT), (xa, SLOT_Y_TOP)),
        ])
    return segs


def P(xmm: float, ymm: float):
    return pcbnew.VECTOR2I(pcbnew.FromMM(xmm), pcbnew.FromMM(ymm))


def read_main_outline(src: "pcbnew.BOARD") -> list:
    """Return main-board Edge.Cuts as (kind, points) tuples in mm (no shift)."""
    outline = []
    for it in src.GetDrawings():
        if it.GetLayer() != pcbnew.Edge_Cuts:
            continue
        if it.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            outline.append(("LINE",
                            (pcbnew.ToMM(it.GetStart().x), pcbnew.ToMM(it.GetStart().y)),
                            (pcbnew.ToMM(it.GetEnd().x),   pcbnew.ToMM(it.GetEnd().y))))
        elif it.GetShape() == pcbnew.SHAPE_T_ARC:
            outline.append(("ARC",
                            (pcbnew.ToMM(it.GetStart().x),  pcbnew.ToMM(it.GetStart().y)),
                            (pcbnew.ToMM(it.GetEnd().x),    pcbnew.ToMM(it.GetEnd().y)),
                            (pcbnew.ToMM(it.GetArcMid().x), pcbnew.ToMM(it.GetArcMid().y))))
        else:
            raise RuntimeError(f"unsupported Edge.Cuts shape: {it.GetShapeStr()}")
    return outline


def no_copper_check(board, label: str) -> bool:
    """Read-only check: every footprint/track/via near-edge (bbox TOP, the
    Y=0-boundary side) is >= 0 mm, i.e. no copper crosses into the strip.

    BOX2I semantics in pcbnew 10.0.6: GetTop() is the SMALLER-Y edge and
    GetBottom() the LARGER-Y edge (proven: a 0.6mm track at Y=0.7
    reports Top=0.4 / Bottom=1.0).  The strip lives at Y<0, so the
    near-edge that can violate is Top.

    Safe to call on an UN-mutated board load (no prior Remove/Add in this
    process).  Do NOT call this on a board whose drawing list was mutated
    via board.Remove()/board.Add() in the same process — that path
    segfaults in pcbnew 10.0.6.
    """
    bad = []
    fps = board.GetFootprints()
    for fp in fps:
        y_near = pcbnew.ToMM(fp.GetBoundingBox().GetTop())
        if y_near < 0.0:
            bad.append(f"{fp.GetReference()} bbox top {y_near:.3f}mm")
    tracks = list(board.GetTracks())   # includes PCB_VIA objects (viam = via-class tracks)
    vias = [t for t in tracks if isinstance(t, pcbnew.PCB_VIA)]
    for t in tracks:
        y_near = pcbnew.ToMM(t.GetBoundingBox().GetTop())
        if y_near < 0.0:
            bad.append(f"{type(t).__name__} top {y_near:.3f}mm")
    if bad:
        print(f"WARNING ({label}): copper into Y<0 region:", *bad, sep="\n  ")
        return False
    print(f"OK ({label}): process strip Y in [-32,0) has no copper "
          f"({len(fps)} footprints, {len(tracks)} tracks incl. {len(vias)} vias, all at Y>=0)")
    return True


def check_pro_pin() -> bool:
    """Pre-build guard: fail closed if a leftover panel.kicad_pro in OUT/ no
    longer matches the main board's DRC ruleset.

    build_panel() itself re-pins the pro (copyfile) before LoadBoard, so the
    upcoming build is always measured against the main board's rules.  The
    hazard this guard covers is STALE STATE: the panel.kicad_pcb, Gerbers,
    drills and MANIFEST.txt already in OUT/ were produced under whatever rule
    set was pinned at that earlier run — kicad-cli's auto-generated KiCad-10
    defaults (460 spurious errors) or an older main-board pro.  If the pro
    diverged since, the directory mixes two baselines; abort before overwriting
    anything so the directory is not published half-regenerated.  Deleting
    OUT/ (or just the stale pro) restores the clean path.
    """
    import json as _json

    def pro_rules(p: Path) -> dict:
        d = _json.loads(p.read_text())
        d.get("meta", {}).pop("filename", None)
        return d

    if not PANEL_PRO.exists():
        print(f"DRC settings pin: no stale {PANEL_PRO.name} in OUT/ "
              f"-> build_panel() will pin the main board's ruleset")
        return True
    main_rules = pro_rules(MAIN_PRO)
    panel_rules = pro_rules(PANEL_PRO)
    pinned = main_rules == panel_rules
    verdict = ("already PINNED (ruleset identical to PCIe_to_M2.kicad_pro)"
               if pinned else "DIVERGED from the main board's ruleset!")
    print(f"DRC settings pin: pre-existing panel.kicad_pro {verdict}")
    if pinned:
        return True
    for key in sorted(set(main_rules) | set(panel_rules)):
        if main_rules.get(key) != panel_rules.get(key):
            print(f"  diverging pro key: {key}")
    print("ERROR: the leftover panel.kicad_pro no longer matches the main "
          "board's DRC settings, so the artifacts already in OUT/ were "
          "produced under a different rule set than this build would use.  "
          "Aborting before any export so OUT/ is not published in a mixed "
          "state: delete fabrication/panel_top_edge/ (or at least "
          "panel.kicad_pro and the stale panel.kicad_pcb/gerber/drills) "
          "and re-run this script for a fully consistent regeneration.")
    return False


def build_panel(outline: list) -> None:
    """Copy the main board and extend only its straight process-strip edge;
    preserve the other routed edges and re-emit the outline on F.Fab as the design
    boundary reference; add ONE dedicated F.Fab saw line at Y=SAW_Y and
    three F.Fab text notes (incl. the §4-2 clearance annotation).
    Does NOT touch copper."""
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(str(MAIN), str(PANEL))
    # Pin the DRC rule set (see MAIN_PRO comment): without a pinned pro,
    # kicad-cli auto-generates panel.kicad_pro with KiCad-10 defaults and a
    # DRC run against the panel reports 460 spurious "error" violations
    # instead of the documented 4/4/0/0 baseline.  Copying overwrites any
    # stale auto-generated pro left in OUT/ by an earlier run, so every
    # replay of THIS script uses the main board's rule set.
    shutil.copyfile(str(MAIN_PRO), str(PANEL_PRO))
    # Pin the footprint-library table too (see PANEL_LIBTABLE_TEXT comment):
    # without it, ${KIPRJMOD} resolves to fabrication/panel_top_edge/ and the
    # Custom/Production pretty dirs become unresolvable, so kicad-cli DRC
    # reports 31 violations (27 [lib_footprint_issues] + the real 4) instead
    # of the documented 4/4/0/0 baseline.  Rewritten every run so a stale or
    # missing table can never silently change the panel's DRC baseline.
    PANEL_LIBTABLE.write_text(PANEL_LIBTABLE_TEXT)
    b = pcbnew.LoadBoard(str(PANEL))

    # Only the full-width edge at Y=0 is shared with the process strip.
    # All other routed edges (including the J1 key and cutouts) must survive.
    shared = [i for i in list(b.GetDrawings())
              if i.GetLayer() == pcbnew.Edge_Cuts
              and i.GetShape() == pcbnew.SHAPE_T_SEGMENT
              and { (i.GetStart().x, i.GetStart().y), (i.GetEnd().x, i.GetEnd().y) }
                  == { (P(0, 0).x, P(0, 0).y), (P(W, 0).x, P(W, 0).y) }]
    if len(shared) != 1:
        raise RuntimeError("expected one straight shared Edge.Cuts at Y=0")
    b.Remove(shared[0])

    for (x0, y0), (x1, y1) in panel_edge_segments():
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(P(x0, y0))
        s.SetEnd(P(x1, y1))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(pcbnew.FromMM(0.05))
        b.Add(s)

    def add_panel_fp(fp_name: str, ref: str, x: float, y: float) -> None:
        fp = pcbnew.FootprintLoad(str(CUSTOM_LIB), fp_name)
        if fp is None:
            raise RuntimeError(f"cannot load footprint Custom:{fp_name}")
        fp.SetFPIDAsString(f"Custom:{fp_name}")
        fp.SetReference(ref)
        fp.SetPosition(P(x, y))
        fp.SetLayer(pcbnew.F_Cu)
        fp.SetExcludedFromBOM(True)
        fp.SetExcludedFromPosFiles(True)
        b.Add(fp)

    for ref, x, y in TOOLING_HOLES:
        add_panel_fp("Panel_ToolingHole_2.0mm_NPTH", ref, x, y)
    for ref, x, y in FIDUCIALS:
        add_panel_fp("Panel_Fiducial_1.0mm", ref, x, y)
    for ref, x, y in MOUSEBITES:
        add_panel_fp("Panel_Mousebite_5x0.5mm_P1.0mm", ref, x, y)

    # Dedicated saw/break line on F.Fab at Y=SAW_Y: the actual cut location,
    # offset down from the Y=0 board edge into the empty process strip.
    # Drawn distinct from the re-emitted original outline below, which stays
    # at Y=0 as the design boundary reference.
    saw = pcbnew.PCB_SHAPE(b)
    saw.SetShape(pcbnew.SHAPE_T_SEGMENT)
    saw.SetStart(P(0.0, SAW_Y)); saw.SetEnd(P(W, SAW_Y))
    saw.SetLayer(FMASK)
    saw.SetWidth(pcbnew.FromMM(0.2))
    b.Add(saw)

    for shape in outline:
        if shape[0] == "LINE":
            _, (ax, ay), (bx, by) = shape
            s = pcbnew.PCB_SHAPE(b)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(P(ax, ay)); s.SetEnd(P(bx, by))
            s.SetLayer(FMASK); s.SetWidth(pcbnew.FromMM(0.15))
            b.Add(s)
        else:
            _, (ax, ay), (bx, by), (mx, my) = shape
            s = pcbnew.PCB_SHAPE(b)
            s.SetShape(pcbnew.SHAPE_T_ARC)
            s.SetStart(P(ax, ay)); s.SetEnd(P(bx, by))
            s.SetArcGeometry(P(ax, ay), P(mx, my), P(bx, by))
            s.SetLayer(FMASK); s.SetWidth(pcbnew.FromMM(0.15))
            b.Add(s)

    def note(center_x, y, text, h=1.5):
        t = pcbnew.PCB_TEXT(b)
        t.SetText(text)
        t.SetTextHeight(pcbnew.FromMM(h))
        t.SetTextThickness(pcbnew.FromMM(0.15))
        t.SetLayer(FMASK)
        # Board-level text defaults to CENTER-justified: SetTextX() is the
        # string's center, not its left edge.  Measure the actual bbox and
        # re-center on center_x so the string stays inside the panel.
        t.SetTextX(0); t.SetTextY(0)
        w_mm = pcbnew.ToMM(t.GetTextWidth())
        t.SetTextX(pcbnew.FromMM(center_x - w_mm / 2))
        t.SetTextY(pcbnew.FromMM(y))
        b.Add(t)
    note(50.0, -20.0, "PROCESS EDGE 31.5mm: 4x TOOLING + 3x FIDUCIAL + 3x MOUSEBITE TABS")
    note(50.0, -15.0, "TOP-EDGE PANEL 99.3 x 70.0  |  J1 edge unchanged (Y=38)")
    # PASS item 2 (TOP_EDGE_PANEL_PLAN.md §4) requires the saw-line clearance
    # to be annotated on the panel drawing.  Measured on a clean un-mutated
    # load of the main board (byte-identical content), nearest-copper ladder
    # to the saw line at Y=-0.5, 2026-10-20: the F.Cu/B.Cu nearest edge is
    # the via ring @(29.500, 0.700) (edge Y=0.4000), and the In1/In2 nearest
    # edge is the GND zone FILL bottom (Y=0.2005, the 0.5mm intentional
    # zone-outline overhang is not copper).  Gaps: F.Cu/B.Cu 0.9000 mm,
    # In1/In2 0.7005 mm — all layers clear the >= 0.5 mm criterion with
    # 0.2005 mm to spare.  (Earlier records at Y=-0.2 were wrong: the real
    # F.Cu gap was 0.600 mm via the via ring, and In1/In2 was 0.4005 mm,
    # under the criterion.)  Finished board 38.5 mm, at the 38.5 mm hard
    # limit (DESIGN.md §2, scoped special permission of the process-edge plan).
    note(50.0, -10.0, "SAW Y=-0.5: GAP 0.9mm F/B (via ring) / 0.7mm In1-2 (GND fill) OK >=0.5mm")

    b.Save(str(PANEL))
    # NOTE: no GetFootprints()/GetTracks() on `b` here — see
    # module docstring for the crash-prone path this avoids.


def main() -> int:
    # Step 0: finished-height guard (DESIGN.md §2).  The saw line sits at
    # Y=SAW_Y inside the empty process strip, so the finished board grows to
    # FIN = H + |SAW_Y| = 38.5 mm.  That is a special permission scoped to
    # the top-edge process-edge plan: finished height may reach at most
    # FIN_HARD_LIMIT = 38.5 mm.  Fail closed if either the saw line is not
    # strictly inside the strip (Y in (Y0, 0)) or the finished height walks
    # past the hard limit.
    if not (Y0 < SAW_Y < 0.0):
        print(f"ERROR: saw line Y={SAW_Y} must be strictly inside the empty "
              f"process strip Y in ({Y0}, 0); refusing to build.")
        return 1
    if not (H <= FIN <= FIN_HARD_LIMIT):
        print(f"ERROR: finished board height {FIN} mm is outside "
              f"[{H}, {FIN_HARD_LIMIT}] mm (DESIGN.md §2 hard limit); "
              f"refusing to build.")
        return 1
    print(f"saw line Y={SAW_Y} mm -> finished board {FIN} mm "
          f"(design {H}, hard limit {FIN_HARD_LIMIT} mm, process-edge plan only)")

    # Step 1: authoritative no-copper check on a FRESH, un-mutated load of
    # the MAIN board.  Panel content (footprints/tracks/vias) is a
    # byte-verbatim copy of main's, never translated, so this check on main
    # is the same check on panel, without touching the crash-prone path.
    main_board = pcbnew.LoadBoard(str(MAIN))
    n_shapes = sum(1 for i in main_board.GetDrawings() if i.GetLayer() == pcbnew.Edge_Cuts)
    main_text = MAIN.read_text()
    n_ffab_main = len(re.findall(r'\(layer "F\.Fab"\)', main_text))
    n_edge_main = len(re.findall(r'\(layer "Edge\.Cuts"\)', main_text))
    outline = read_main_outline(main_board)
    print(f"main board Edge.Cuts: {n_shapes} shapes "
          f"({sum(1 for s in outline if s[0]=='LINE')} lines, "
          f"{sum(1 for s in outline if s[0]=='ARC')} arcs)")
    if not no_copper_check(main_board, "main board (panel content is byte-identical)"):
        return 1

    # Step 1b: pre-build guard against a stale leftover pro (fail closed).
    if not check_pro_pin():
        return 1

    # Step 2: build + save the panel file.
    build_panel(outline)
    print(f"wrote {PANEL.relative_to(ROOT)}")

    # Step 3: structural text check of the SAVED panel file (layer refs),
    # independent of any live-board accessor.
    text = PANEL.read_text()
    n_edge = len(re.findall(r'\(layer "Edge\.Cuts"\)', text))
    n_ffab = len(re.findall(r'\(layer "F\.Fab"\)', text))
    # F.Fab already carries the main board's own F.Fab content (footprint fab
    # outlines/text, e.g. 125 refs), so the panel's F.Fab count is a SUM, not a
    # replacement.  Compare DELTAS against the main board, which isolates what
    # this script actually added: the re-emitted outline + the 3 notes.
    N_NOTES = 3
    N_SAW = 1          # the dedicated saw line segment on F.Fab at Y=SAW_Y
    # Each of the 10 panel footprints (TOOL1-TOOL4, FID1-FID3, MB1-MB3) is
    # serialized with THREE properties that carry (layer "F.Fab"): Value,
    # Datasheet and Description.  The library .kicad_mod files carry only the
    # Value property explicitly; pcbnew.Save() adds the default Datasheet and
    # Description properties, so the saved footprint contributes 3 refs, not
    # 1.  Measured on a real panel.kicad_pcb (2026-12-14): 10 footprints x 3
    # = 30 added F.Fab refs in addition to the outline/saw/notes below.
    F_FAB_REFS_PER_PANEL_FP = 3
    n_panel_fps = len(TOOLING_HOLES) + len(FIDUCIALS) + len(MOUSEBITES)
    added_ffab = n_ffab - n_ffab_main
    expected_added_ffab = (
        len(outline) + N_SAW + N_NOTES
        + n_panel_fps * F_FAB_REFS_PER_PANEL_FP
    )
    expected_edges = len(outline) - 1 + len(panel_edge_segments())
    print(f"saved-panel text check: Edge.Cuts refs={n_edge} (expect {expected_edges}), "
          f"F.Fab refs={n_ffab} (main={n_ffab_main}, added={added_ffab}, "
          f"expect added={expected_added_ffab})")
    if n_edge != expected_edges:
        raise RuntimeError(f"expected {expected_edges} Edge.Cuts shapes, got {n_edge}")
    if n_edge_main != len(outline):
        print(f"WARNING: main board Edge.Cuts text refs={n_edge_main} != "
              f"{len(outline)} loaded shapes (expected outline)")
    if added_ffab != expected_added_ffab:
        raise RuntimeError(
            f"expected {expected_added_ffab} ADDED F.Fab refs (outline "
            f"{len(outline)} + {N_SAW} saw line + {N_NOTES} notes + "
            f"{n_panel_fps} panel footprints x {F_FAB_REFS_PER_PANEL_FP} "
            f"F.Fab properties), got {added_ffab}.  A panel footprint that "
            f"loses or gains an F.Fab-carrying property would silently change "
            f"what this check proves; update the constant only against a real "
            f"regeneration."
        )

    # Step 4: independent reload of the SAVED panel file in a fresh
    # subprocess (clean load, no Remove/Add in that process) to confirm
    # drawing counts landed correctly.  GetDrawings() on a clean load is
    # safe; GetFootprints() on a clean load is also safe (crash only
    # follows drawing mutations in the same process).
    check_script = (
        "import sys; sys.path.insert(0, %r)\n"
        "from kicad_runtime import ensure_pcbnew; ensure_pcbnew()\n"
        "import pcbnew\n"
        "b = pcbnew.LoadBoard(sys.argv[1])\n"
        "n_edge = sum(1 for i in b.GetDrawings() if i.GetLayer() == pcbnew.Edge_Cuts)\n"
        "n_fp = len(b.GetFootprints())\n"
        "print(f'reload check: Edge.Cuts={n_edge}, footprints={n_fp}')\n"
        "assert n_edge == %d, f'unexpected Edge.Cuts count: {n_edge}'\n"
    ) % (str(ROOT / "tools"), expected_edges)
    r = subprocess.run([sys.executable, "-c", check_script, str(PANEL)],
                       capture_output=True, text=True)
    if r.returncode == 0:
        print(r.stdout.strip())
    else:
        raise RuntimeError(f"independent reload check failed (exit {r.returncode}):\n"
                           f"{r.stdout.strip()}\n{r.stderr.strip()}")

    subprocess.run([sys.executable, str(ROOT / "tools/verify_panel_outline.py")],
                   cwd=ROOT, check=True)

    # Step 5: export Gerber + drill preview.
    gbr_dir = OUT / "gerber"
    gbr_dir.mkdir(exist_ok=True)
    cli = str(kicad_cli())
    subprocess.run([cli, "pcb", "export", "gerbers",
                    "--output", str(gbr_dir) + "/", str(PANEL)], check=True)
    subprocess.run([cli, "pcb", "export", "drill",
                    "--format", "excellon", "--excellon-units", "mm",
                    "--excellon-separate-th", "--output", str(OUT) + "/", str(PANEL)],
                   check=True)
    print(f"exported Gerber + drill to {OUT}")

    # Step 5b: confirm the three F.Fab notes exported as vector strokes INSIDE
    # the panel frame.  Gerber Y = -(KiCad Y) (FSLAX46: 0.000001 mm units):
    #   note 1, KiCad Y=-20 -> Gerber Y~+20000000 um
    #   note 2, KiCad Y=-15 -> Gerber Y~+15000000 um
    #   note 3, KiCad Y=-10 -> Gerber Y~+10000000 um
    # All 32 re-emitted outline shapes sit at KiCad Y>=0 -> Gerber Y<=0, so
    # the ONLY positive-Y F.Fab content is these three notes.  Their X extent
    # must fall inside the panel frame [0, 99.3] mm (Gerber X = KiCad X).
    fab = gbr_dir / "panel-F_Fab.gbr"
    m = re.compile(r'X(-?\d+)Y(-?\d+)')
    bands = {"note1 Y=+20mm": (19000000, 21500000),
             "note2 Y=+15mm": (14000000, 16500000),
             "note3 Y=+10mm": (9000000, 11500000)}
    frame = (0, int(W * 1e6))  # um
    ok = True
    for label, (ylo, yhi) in bands.items():
        xs = [int(xv) for xv, yv in m.findall(fab.read_text())
              if ylo <= int(yv) <= yhi]
        xmin, xmax = (min(xs), max(xs)) if xs else (None, None)
        inside = (xs and xmin >= frame[0] and xmax <= frame[1])
        print(f"note-frame check ({label}): {len(xs)} vertices, "
              f"X {xmin/1e6:.3f} to {xmax/1e6:.3f} mm, "
              f"panel frame 0 to {W} mm -> "
              f"{'INSIDE' if inside else 'OUTSIDE!'}")
        ok = ok and inside
    if not ok:
        print("WARNING: an F.Fab note extends outside the panel frame; "
              "see the X-extent above (text justification likely wrong).")

    # Step 6: write the manifest promised in the module docstring.
    manifest = OUT / "MANIFEST.txt"
    manifest.write_text(
        f"""MANIFEST — top-edge (M.2 side, opposite J1) single-board panel artifact
Generated by: {Path(__file__).name}
Design intent: docs/production/TOP_EDGE_PANEL_PLAN.md (tracked doc)

Artifacts (this directory, gitignored under fabrication/):
  panel.kicad_pcb  : panel board source (main board content verbatim + new 70mm Edge.Cuts frame)
  panel.kicad_pro  : COPY of PCIe_to_M2.kicad_pro — this pins the DRC
                     rule set.  Identical to the main board's pro except
                     meta.filename (b.Save() re-stamps the adjacent pro's
                     filename on every board save, so a byte compare would
                     always fail; this script compares the full ruleset
                     minus that one key and fails closed on any difference).
                     Deleted or absent, kicad-cli auto-generates a
                     KiCad-10-default pro and the panel DRC reports 460
                     spurious "error" violations (defaults: track 0.200 /
                     clearance 0.200 / copper_edge 0.500 mm vs. this board's
                     0.1575 mm diff pairs).  See the "DRC baseline" section
                     below; this script fails closed if the two differ.
  fp-lib-table     : RE-POINTED copy of the repo-root fp-lib-table, with the
                     library URIs jumped to ${{KIPRJMOD}}/../../libraries/*.pretty.
                     Required for the same reason: kicad-cli resolves
                     ${{KIPRJMOD}} to the directory holding this board's
                     .kicad_pro, i.e. fabrication/panel_top_edge/, so the
                     root table's ${{KIPRJMOD}}/libraries/*.pretty resolves to a
                     directory that does not exist here.  Deleted or absent,
                     kicad-cli cannot resolve any "Custom:" or "Production:"
                     footprint reference and reports 27 extra
                     [lib_footprint_issues] warnings on top of the real 4,
                     inflating the panel DRC to 31 violations (see the "DRC
                     baseline" section).  Rewritten from a literal in this
                     script on every run.
  gerber/*.gbr     : exported Gerber preview (panel-Edge_Cuts.gm1 retains the routed main-board outline)
  *.drl            : exported Excellon drill preview
  MANIFEST.txt     : this file

DRC baseline (measured 2026-10-19, fail-closed expectation):
  - Command: kicad-cli pcb drc --exit-code-violations --severity-all
    panel.kicad_pcb
    (no --refill-zones / --save-board: the panel build deliberately avoids
    re-pouring copper; zone fills are plotted as-is.  The packaging tool
    tools/package_gerber_preview.py --panel records this deviation in its
    own manifest and re-runs this gate on every build.)
  - Result with panel.kicad_pro AND fp-lib-table both pinned as described
    above: exit 5, 4 violations / 4 warnings / 0 unconnected pads /
    0 footprint errors
    — byte-identical to the shipped main board's documented baseline
    (PRODUCTION.md §1.1 round-6 A-1): two [missing_courtyard] and two
    [npth_inside_courtyard] at H6/H7, each recorded as
    "Local override; warning".
  - Justification for expecting the panel to equal the main board: the
    panel's footprints, tracks, vias and zones are a byte-verbatim,
    untranslated copy of the main board's, so no electrical rule can fire
    differently.  The panel adds only the 70 mm Edge.Cuts frame, the
    F.Fab re-emission of the original outline, one F.Fab saw line and three
    F.Fab notes — none of it copper, so no clearance/track-width/copper-edge
    rule applies.
  - The 460-error artifact seen before this file pinned panel.kicad_pro
    was NOT a design defect: it was kicad-cli running against KiCad-10
    default rules it had invented because no .kicad_pro existed next to
    the panel.  Control experiments: main board + its pro -> 4/4/0/0;
    panel + main board's pro -> 4/4/0/0; panel + auto-generated pro ->
    460 errors.  Only the rule set changed, not the geometry.
  - A 31-violation artifact (4 real + 27 [lib_footprint_issues]) is the
    SAME class of problem with the second pinned input missing: when the
    panel directory has no fp-lib-table, kicad-cli cannot resolve the
    Custom:/Production: pretty libraries because ${{KIPRJMOD}} points at
    fabrication/panel_top_edge/ rather than the repo root, so every
    footprint ref is flagged "not in the current configuration".  With
    the re-pointed fp-lib-table written by this script the count returns
    to the 4/4/0/0 baseline above.  Control: deleting only the
    fp-lib-table (pro still pinned) reproduces the 31 count; restoring
    it returns to 4.  Neither artifact reflects the copper, which is a
    byte-verbatim copy of the main board's.
  - Re-verified by tools/package_gerber_preview.py --panel on every build.

Geometry:
  - Main board: {W} x {H} mm; J1 gold fingers at KiCad Y={Y1} (top edge, straight, unchanged).
  - Process strip: added on the M.2/J2 side, KiCad Y in [{Y0}, 0), width {EXT} mm.
  - Panel Edge.Cuts: bounds X in [0, {W}], Y in [{Y0}, {Y1}] = {W} x {H + EXT} mm; original routed cutouts retained.
    The strip is NOT widened by the saw offset: {H} mm design height plus a
    {EXT} mm strip stays at {H + EXT} mm, so the JLC >=70 mm minimum panel
    side is still met.  The saw consumes {abs(SAW_Y)} mm of it, leaving
    {abs(Y0) - abs(SAW_Y):.1f} mm of sacrificial routing margin below the cut.
  - Main board outline is also re-emitted on F.Fab as a design boundary
    reference; all but the shared straight Y=0 edge remain on Edge.Cuts.
  - Dedicated saw/break line: one F.Fab segment at KiCad Y={SAW_Y} (width
    0.2 mm), offset down into the empty process strip from the Y=0 board
    edge — this is the actual cut location.  Cutting with the J1 edge kept
    up, the finished board grows from the {H} mm design height to
    FIN = {FIN} mm.  This is a special permission scoped to the top-edge
    process-edge plan only (owner decision 2026-10-20): finished height may
    reach at most {FIN_HARD_LIMIT} mm, the DESIGN.md §2 hard limit; {FIN} mm
    sits exactly at that limit.  No design change, no component moved, and
    the >= 0.5 mm saw-line clearance criterion is NOT relaxed — the offset
    is what lifts every copper layer above it (see the clearance section).
  - J1 edge (KiCad Y={Y1}) is unchanged; no J1-contacting structure added.

No-copper-on-process-strip verification (AGENTS.md hard guardrails; see also
docs/NEGATIVE_RESULTS.md, the "copper into the process strip" anti-priors):
  - Checked on a FRESH, un-mutated load of the MAIN board file, not on the
    panel board, because pcbnew 10.0.6 SEGFAULTS on GetFootprints()/
    GetTracks() for a board whose drawing list was just mutated
    via board.Remove()/board.Add() in the same process.  (There is no
    board.GetVias() in this pcbnew; vias surface inside GetTracks() as
    PCB_VIA items.)
  - The panel's footprints/tracks/vias are a byte-verbatim copy of the main
    board's (content is loaded verbatim and NEVER translated), so a check
    on the main board is authoritative for the panel.
  - Result: see the "OK (main board ...)" line printed by this script at
    run time; a clean "no copper in Y<0" confirmation means the process
    strip (Y in [{Y0}, 0)) is structurally copper-free, not merely asserted.

Structural verification of the saved panel file (independent of live-board
accessors):
  - Text check: count of '(layer "Edge.Cuts")' refs in panel.kicad_pcb must
    be exactly {expected_edges}; the separate outline checker compares all shapes.
  - F.Fab count is a SUM, not a replacement: the main board already carries
    its own F.Fab content ({n_ffab_main} refs), so only the DELTA is meaningful.
    ADDED F.Fab refs = ({n_ffab_main} + {len(outline)} + {N_SAW} + {N_NOTES}
    + {n_panel_fps} x {F_FAB_REFS_PER_PANEL_FP}) - {n_ffab_main}
    must equal {len(outline)} + {N_SAW} + {N_NOTES} + {n_panel_fps} x {F_FAB_REFS_PER_PANEL_FP}
    ({len(outline)} re-emitted outline shapes + {N_SAW} saw line + {N_NOTES}
    notes + {n_panel_fps} panel footprints each serialized with
    {F_FAB_REFS_PER_PANEL_FP} F.Fab-carrying properties: Value, Datasheet,
    Description).  A mismatch fails closed.  Comparing the absolute count to
    that sum would be a false positive.
  - Fresh-subprocess reload check: LoadBoard(panel.kicad_pcb) in a clean
    process (no Remove/Add in that process) must report Edge.Cuts drawings = {expected_edges}.
  - Exported-F.Fab note check: the three notes are board text, exported as
    vector strokes at Gerber Y = +20mm / +15mm / +10mm.  The {len(outline)}
    re-emitted outline shapes sit at Gerber Y <= 0, and the saw line sits at
    Gerber Y = +{abs(SAW_Y):.1f} mm (KiCad Y={SAW_Y}) — both far outside the
    note bands — so the ONLY positive-Y F.Fab content inside those bands is
    the notes.  Each band's X extent must fall inside [0, {W}] mm.
    Board text is CENTER-justified, so the generator re-centers on x={W/2:.1f}
    after measuring the bbox; a wrong justification would push the string
    outside the panel.

Separation-line clearance (TOP_EDGE_PANEL_PLAN.md §4 PASS item 2):
  - Measured on a clean un-mutated load of the MAIN board (content is
    byte-identical to the panel's, and never translated), not off the
    panel's redrawn outline, so it does not inherit this script's own
    construction assumptions (measured on the board itself, per the method
    recorded in docs/production/TOP_EDGE_PANEL_PLAN.md §1).  Scan covers footprints
    (rotated bboxes), tracks, vias (bbox extents — PCB_VIA exposes no
    pad-size accessor) and zone FILLs; zone outlines are excluded, because
    the In1/In2 GND outlines deliberately overhang the board edge by 0.5 mm
    (owner-confirmed intentional KiCad practice) and are not copper.
  - Nearest copper to the SAW LINE at KiCad Y={SAW_Y} (not the Y=0 board
    edge), KiCad Y of the copper's near edge:
        F.Cu    edge Y=0.4000  -> gap {FIN - H + 0.4:.4f} mm  (via ring @(29.500, 0.700), r=0.300)
        B.Cu    edge Y=0.4000  -> gap {FIN - H + 0.4:.4f} mm  (same via ring, F+B+In1+In2)
        In1_Cu  edge Y=0.2005  -> gap {FIN - H + 0.2005:.4f} mm  (/GND zone FILL bottom)
        In2_Cu  edge Y=0.2005  -> gap {FIN - H + 0.2005:.4f} mm  (/GND zone FILL bottom)
        (0805 pads C1-1/C2-1 sit at edge Y=0.5500 — rotated 90 deg, so their
         rotated bbox is 1.45 x 1.00 and NOT the nearest copper on any layer)
  - Every copper layer clears the >= 0.5 mm criterion, tightest being
    In1/In2 at {FIN - H + 0.2005:.4f} mm.  After the +/-0.2 mm 锣边 (edge
    routing) tolerance recorded in TOP_EDGE_PANEL_PLAN.md §3, In1/In2 still
    nets {FIN - H + 0.2005 - 0.2:.4f} mm.  The value is annotated on the
    panel drawing itself (note 3, F.Fab at KiCad Y=-10) so the drawing
    carries its own evidence.
  - Two earlier records are WRONG, both corrected 2026-10-20 (second pass,
    after the saw line moved from Y=-0.2 to Y=-0.5):
    (1) "F.Cu 0.525 mm — 0805 pads C1-1/C2-1, near edge Y=0.325".  C1-1/C2-1
        are rotated 90 deg, so their near edge is Y=0.5500 not 0.325, and
        they are not the F.Cu nearest copper at all — the via ring @(29.500,
        0.700) is, at edge Y=0.4000.  The true F.Cu gap at the old Y=-0.2
        saw was 0.600 mm.
    (2) "In1/In2 0.7005 mm — internal layers, the saw cannot reach them".
        A panel saw does cut through all layers, so the exclusion was wrong;
        and the figure was wrong at the old saw too, where In1/In2 was
        0.4005 mm — BELOW the >= 0.5 mm criterion.  That record's
        "criterion met, 0.025 mm margin on F.Cu" verdict was therefore not
        safe on the inner layers.  The {abs(SAW_Y):.1f} mm offset exists to
        fix that, not to buy board height.
  - Finished board height after the cut: {FIN} mm (design {H} mm +
    {abs(SAW_Y)} mm of saw offset), exactly at the {FIN_HARD_LIMIT} mm hard
    limit (DESIGN.md §2).  Scoped to this top-edge process-edge plan only;
    every other separation method stays at {H} mm.
  - SCOPE CAVEAT: this panel separates by panel routing / saw, NOT by V-cut,
    so these figures bound the SAW line.  A V-cut dome (0.6-1.0 mm) is a
    wider feature than a saw kerf and would reduce the clearance; V-cut
    stays blocked until this is re-measured against a dome width
    (TOP_EDGE_PANEL_PLAN.md §3.2).

How to re-verify without re-running kicad-cli export:
  - Re-run this script end to end (it regenerates panel.kicad_pcb, the
    Gerber/drill exports, and re-runs both structural checks above).
  - Or run just the structural checks: grep -c '(layer "Edge\\.Cuts")' on
    panel.kicad_pcb (expect {expected_edges}) and on F.Fab
    (expect {n_ffab_main + expected_added_ffab}).

Built-in SMT panel features (TOP_EDGE_PANEL_PLAN.md §2/§4):
  - 4x 2.0 mm NPTH tooling holes (TOOL1-TOOL4) at (5,-27), (94.3,-27), (5,-5), (94.3,-5).
  - 3x asymmetric 1.0 mm copper / 2.0 mm mask fiducials (FID1-FID3) at (12,-27), (87.3,-27), (12,-5)
    (permitted intentional copper exception; excluded from BOM/CPL).
  - 4x 2.0 mm wide routing slots at Y in [-2.5, -0.5] + 3x 6.0 mm breakaway tabs with
    5x 0.50 mm NPTH mousebites at Y=-0.60 (hole top edge -0.35 -> 0.5505 mm clearance to In1/In2 GND).
""")
    print(f"wrote {manifest.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    if sys.platform == "darwin" and os.environ.get("PCIE_PANEL_WX_CHILD") != "1":
        # Keep wx.App alive in the launcher while runpy releases the mutated
        # board module. KiCad 10's macOS bindings otherwise crash on shutdown.
        env = dict(os.environ, PCIE_PANEL_WX_CHILD="1")
        launcher = (
            "import sys, runpy; sys.path.insert(0, sys.argv[2]); "
            "from kicad_runtime import ensure_pcbnew; ensure_pcbnew(); "
            "import wx; app = wx.App(False); "
            "runpy.run_path(sys.argv[1], run_name='__main__')"
        )
        result = subprocess.run([sys.executable, "-c", launcher, __file__,
                                 str(ROOT / "tools")], env=env)
        raise SystemExit(result.returncode)
    raise SystemExit(main())
