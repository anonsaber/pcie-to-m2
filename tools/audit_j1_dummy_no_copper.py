#!/usr/bin/env python3
"""Verify J1 active fingers and the x8-only mechanical dummy tongue."""

from pathlib import Path
import os
import re
import sys

KICAD_ROOT = Path("/Applications/KiCad/KiCad.app/Contents")
KICAD_PYTHON = KICAD_ROOT / "Frameworks/Python.framework/Versions/3.9/bin/python3.9"
KICAD_SITE = KICAD_ROOT / "Frameworks/Python.framework/Versions/3.9/lib/python3.9/site-packages"
if os.environ.get("PCIE_M2_KICAD_PYTHON") != "1":
    if not KICAD_PYTHON.exists():
        raise SystemExit(
            "KiCad Python not found. Run this audit on a machine with KiCad installed: "
            f"{KICAD_PYTHON}"
        )
    env = dict(os.environ, PCIE_M2_KICAD_PYTHON="1")
    os.execve(str(KICAD_PYTHON), [str(KICAD_PYTHON), *sys.argv], env)
sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402
from kicad_net_names import find_net, net_of


BOARD = Path("PCIe_to_M2.kicad_pcb")
ZONE_NAME = "J1_DUMMY_ALL_COPPER_KEEPOUT"
BEVEL_ZONE_NAME = "J1_BEVEL_INNER_COPPER_KEEPOUT"
ACTIVE_PAD_MAX_X_MM = 82.01
DUMMY_X_MIN_MM = 84.15
DUMMY_X_MAX_MM = 99.30
DUMMY_Y_MIN_MM = 30.60
DUMMY_Y_MAX_MM = 37.90
BEVEL_X_MIN_MM = 47.90
BEVEL_X_MAX_MM = 99.35
BEVEL_Y_MIN_MM = 36.40
BEVEL_Y_MAX_MM = 38.10
BEVEL_DEPTH_MM = 1.60
COPPER_LAYERS = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)
INNER_LAYERS = (pcbnew.In1_Cu, pcbnew.In2_Cu)
MASK_LAYERS = (pcbnew.F_Mask, pcbnew.B_Mask)


def mm(value):
    return pcbnew.ToMM(value)


def bbox_tuple(item):
    box = item.GetBoundingBox()
    return mm(box.GetLeft()), mm(box.GetTop()), mm(box.GetRight()), mm(box.GetBottom())


def overlaps_dummy(item):
    left, top, right, bottom = bbox_tuple(item)
    return not (
        right <= DUMMY_X_MIN_MM
        or left >= DUMMY_X_MAX_MM
        or bottom <= DUMMY_Y_MIN_MM
        or top >= DUMMY_Y_MAX_MM
    )


def overlaps_bevel(item):
    left, top, right, bottom = bbox_tuple(item)
    return not (
        right <= BEVEL_X_MIN_MM
        or left >= BEVEL_X_MAX_MM
        or bottom <= BEVEL_Y_MIN_MM
        or top >= BEVEL_Y_MAX_MM
    )


def layer_names(board, layer_set):
    return {board.GetLayerName(layer) for layer in layer_set.Seq() if board.IsLayerEnabled(layer)}


def main():
    board_path = Path(sys.argv[1]) if len(sys.argv) > 1 else BOARD
    board = pcbnew.LoadBoard(str(board_path.resolve()))
    findings = []

    j1 = board.FindFootprintByReference("J1")
    if j1 is None:
        findings.append("J1 footprint is missing")
    else:
        pads = list(j1.Pads())
        expected = {f"{side}{number}" for side in "AB" for number in range(1, 33)}
        actual = {pad.GetNumber() for pad in pads}
        if actual != expected or len(pads) != 64:
            findings.append(
                f"J1 pad map differs from A1-A32/B1-B32: count={len(pads)}, "
                f"missing={sorted(expected - actual)}, extra={sorted(actual - expected)}"
            )
        for pad in pads:
            right = mm(pad.GetBoundingBox().GetRight())
            if right > ACTIVE_PAD_MAX_X_MM:
                findings.append(f"J1 pad {pad.GetNumber()} extends into dummy span: right={right:.3f} mm")

    keepouts = [zone for zone in board.Zones() if zone.GetZoneName() == ZONE_NAME]
    if len(keepouts) != 1:
        findings.append(f"Expected exactly one {ZONE_NAME}; found {len(keepouts)}")
    else:
        keepout = keepouts[0]
        required_layers = {"F.Cu", "In1.Cu", "In2.Cu", "B.Cu"}
        actual_layers = layer_names(board, keepout.GetLayerSet())
        if actual_layers != required_layers:
            findings.append(f"Dummy keepout layers differ: {sorted(actual_layers)}")
        flags = {
            "pads": keepout.GetDoNotAllowPads(),
            "tracks": keepout.GetDoNotAllowTracks(),
            "vias": keepout.GetDoNotAllowVias(),
            "zone fills": keepout.GetDoNotAllowZoneFills(),
        }
        for label, enabled in flags.items():
            if not enabled:
                findings.append(f"Dummy keepout does not block {label}")
        left, top, right, bottom = bbox_tuple(keepout)
        if left > DUMMY_X_MIN_MM or right < DUMMY_X_MAX_MM or top > 26.0 or bottom < 38.0:
            findings.append(
                "Dummy keepout does not enclose the complete mechanical tongue: "
                f"bbox=({left:.3f},{top:.3f})-({right:.3f},{bottom:.3f}) mm"
            )

    bevel_keepouts = [zone for zone in board.Zones() if zone.GetZoneName() == BEVEL_ZONE_NAME]
    if len(bevel_keepouts) != 1:
        findings.append(f"Expected exactly one {BEVEL_ZONE_NAME}; found {len(bevel_keepouts)}")
    else:
        keepout = bevel_keepouts[0]
        required_layers = {"In1.Cu", "In2.Cu"}
        actual_layers = layer_names(board, keepout.GetLayerSet())
        if actual_layers != required_layers:
            findings.append(f"Bevel keepout layers differ: {sorted(actual_layers)}")
        flags = {
            "pads": keepout.GetDoNotAllowPads(),
            "tracks": keepout.GetDoNotAllowTracks(),
            "vias": keepout.GetDoNotAllowVias(),
            "zone fills": keepout.GetDoNotAllowZoneFills(),
        }
        for label, enabled in flags.items():
            if not enabled:
                findings.append(f"Bevel keepout does not block {label}")
        left, top, right, bottom = bbox_tuple(keepout)
        if (
            left > BEVEL_X_MIN_MM
            or right < BEVEL_X_MAX_MM
            or top > BEVEL_Y_MIN_MM
            or bottom < BEVEL_Y_MAX_MM
        ):
            findings.append(
                "Bevel keepout does not enclose the required inner-layer band: "
                f"bbox=({left:.3f},{top:.3f})-({right:.3f},{bottom:.3f}) mm"
            )

    for footprint in board.GetFootprints():
        for pad in footprint.Pads():
            if overlaps_dummy(pad):
                findings.append(f"Pad {footprint.GetReference()}.{pad.GetNumber()} overlaps dummy span")
        for item in footprint.GraphicalItems():
            if item.GetLayer() in COPPER_LAYERS + MASK_LAYERS and overlaps_dummy(item):
                findings.append(
                    f"Footprint graphic {footprint.GetReference()} on {board.GetLayerName(item.GetLayer())} "
                    "overlaps dummy span"
                )

    for item in board.Tracks():
        if overlaps_dummy(item):
            kind = "via" if isinstance(item, pcbnew.PCB_VIA) else "track"
            findings.append(f"{kind} {net_of(item)} overlaps dummy span")
        if overlaps_bevel(item) and (
            isinstance(item, pcbnew.PCB_VIA) or item.GetLayer() in INNER_LAYERS
        ):
            kind = "via" if isinstance(item, pcbnew.PCB_VIA) else "inner-layer track"
            findings.append(f"{kind} {net_of(item)} overlaps J1 bevel band")

    for item in board.GetDrawings():
        if item.GetLayer() in COPPER_LAYERS + MASK_LAYERS and overlaps_dummy(item):
            findings.append(f"Board graphic on {board.GetLayerName(item.GetLayer())} overlaps dummy span")

    # Filled-zone sampling verifies that the saved board was actually refilled
    # after the keepout was added. The rule-area checks above enforce exact CAM intent.
    for zone in board.Zones():
        if zone.GetIsRuleArea():
            continue
        for layer in COPPER_LAYERS:
            if not zone.IsOnLayer(layer) or not zone.HasFilledPolysForLayer(layer):
                continue
            x = DUMMY_X_MIN_MM + 0.10
            while x < DUMMY_X_MAX_MM:
                y = DUMMY_Y_MIN_MM + 0.10
                while y < DUMMY_Y_MAX_MM:
                    point = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
                    if zone.HitTestFilledArea(layer, point):
                        findings.append(
                            f"Filled zone {zone.GetZoneName() or net_of(zone)} on "
                            f"{board.GetLayerName(layer)} reaches dummy span near ({x:.2f},{y:.2f}) mm"
                        )
                        y = DUMMY_Y_MAX_MM
                        x = DUMMY_X_MAX_MM
                        break
                    y += 0.25
                x += 0.25

    for zone in board.Zones():
        if zone.GetIsRuleArea():
            continue
        for layer in INNER_LAYERS:
            if not zone.IsOnLayer(layer) or not zone.HasFilledPolysForLayer(layer):
                continue
            x = BEVEL_X_MIN_MM + 0.10
            while x < BEVEL_X_MAX_MM:
                y = BEVEL_Y_MIN_MM + 0.05
                while y < BEVEL_Y_MAX_MM:
                    point = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
                    if zone.HitTestFilledArea(layer, point):
                        findings.append(
                            f"Filled zone {zone.GetZoneName() or net_of(zone)} on "
                            f"{board.GetLayerName(layer)} reaches J1 bevel band near "
                            f"({x:.2f},{y:.2f}) mm"
                        )
                        y = BEVEL_Y_MAX_MM
                        x = BEVEL_X_MAX_MM
                        break
                    y += 0.10
                x += 0.25

    findings = list(dict.fromkeys(findings))
    print("# J1 Active-Finger / Dummy No-Copper Audit\n")
    print(f"Board: `{board_path.name}`")
    print("Expected active contacts: `A1-A32` and `B1-B32` only.")
    print(
        "Dummy audit window: "
        f"`X={DUMMY_X_MIN_MM:.2f}..{DUMMY_X_MAX_MM:.2f} mm`, "
        f"`Y={DUMMY_Y_MIN_MM:.2f}..{DUMMY_Y_MAX_MM:.2f} mm`.\n"
    )
    print(
        "Inner-layer bevel keepout: "
        f"`X={BEVEL_X_MIN_MM:.2f}..{BEVEL_X_MAX_MM:.2f} mm`, "
        f"`Y={BEVEL_Y_MIN_MM:.2f}..{BEVEL_Y_MAX_MM:.2f} mm` "
        f"({BEVEL_DEPTH_MM:.2f} mm inward from the insertion edge).\n"
    )
    if findings:
        print(f"Result: **FAIL** ({len(findings)} findings)\n")
        for finding in findings:
            print(f"- {finding}")
        raise SystemExit(1)
    print(
        "Result: **PASS**. J1 has exactly 64 x4-active contacts; the x8-only mechanical "
        "tongue blocks pads, tracks, vias and copper pours on all four copper layers, and "
        "contains no surface mask opening. The complete x8 mechanical insertion edge also "
        "has a 1.60 mm no-copper band on both inner layers for bevel safety."
    )


if __name__ == "__main__":
    main()
