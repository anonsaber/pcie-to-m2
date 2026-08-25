#!/usr/bin/env python3
"""Clear the remaining JLC DFM end-land and solder-mask danger items."""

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


LIBRARY_DIR = Path("libraries/Production.pretty")
J2_LIBRARY_NAME = "UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195"


def mm(value):
    return pcbnew.FromMM(value)


def point(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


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


def add_end_union(footprint, number, position, net, side):
    pad = pcbnew.PAD(footprint)
    pad.SetNumber(number)
    pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
    pad.SetShape(pcbnew.F_Cu, pcbnew.PAD_SHAPE_CUSTOM)
    pad.SetAnchorPadShape(pcbnew.F_Cu, pcbnew.PAD_SHAPE_RECT)
    pad.SetPosition(position)
    pad.SetOrientation(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
    pad.SetSize(point(0.1, 0.1))
    pad.SetLayerSet(layer_set(pcbnew.F_Cu, pcbnew.F_Mask))
    pad.SetLocalSolderMaskMargin(mm(0.02))
    if net is not None:
        pad.SetNet(net)

    # Preserve the vendor copper for the end contact and adjacent GND contact.
    add_polygon(pad, [(-0.15, -0.775), (0.15, -0.775), (0.15, 0.775), (-0.15, 0.775)])
    if side == "lower":
        add_polygon(
            pad,
            [(0.3501, -0.775), (0.6501, -0.775), (0.6501, 0.775), (0.3501, 0.775)],
        )
        add_polygon(pad, [(0.14, -0.10), (0.36, -0.10), (0.36, 0.10), (0.14, 0.10)])
        add_polygon(
            pad,
            [(-2.4751, 0.1749), (0.2749, 0.1749), (0.2749, 1.3749), (-2.4751, 1.3749)],
        )
    else:
        add_polygon(
            pad,
            [(-0.6502, -0.775), (-0.3502, -0.775), (-0.3502, 0.775), (-0.6502, 0.775)],
        )
        add_polygon(pad, [(-0.36, -0.10), (-0.14, -0.10), (-0.14, 0.10), (-0.36, 0.10)])
        add_polygon(
            pad,
            [(-0.2752, 0.1749), (2.4748, 0.1749), (2.4748, 1.3749), (-0.2752, 1.3749)],
        )
    footprint.Add(pad)


def add_logical_anchor(footprint, number, position, net):
    """Keep schematic pin identity inside copper already supplied by the union."""
    pad = pcbnew.PAD(footprint)
    pad.SetNumber(number)
    pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
    pad.SetShape(pcbnew.F_Cu, pcbnew.PAD_SHAPE_RECT)
    pad.SetPosition(position)
    pad.SetOrientation(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
    pad.SetSize(point(0.1, 0.1))
    pad.SetLayerSet(layer_set(pcbnew.F_Cu))
    if net is not None:
        pad.SetNet(net)
    footprint.Add(pad)


def convert_j2(footprint):
    custom = {
        pad.GetNumber(): pad
        for pad in footprint.Pads()
        if pad.GetShape() == pcbnew.PAD_SHAPE_CUSTOM and pad.GetNumber() in {"1", "75"}
    }
    if set(custom) != {"1", "75"}:
        raise RuntimeError(f"Expected existing J2 end unions, found {sorted(custom)}")

    adjacent = {}
    for number in ("3", "73"):
        candidates = [
            pad for pad in footprint.Pads()
            if pad.GetNumber() == number and pcbnew.F_Cu in set(pad.GetLayerSet().Seq())
        ]
        if len(candidates) != 1:
            raise RuntimeError(f"Expected one copper J2 pad {number}, found {len(candidates)}")
        adjacent[number] = candidates[0]

    union_data = {
        number: (pad.GetPosition(), pad.GetNet())
        for number, pad in custom.items()
    }
    adjacent_data = {
        number: (pad.GetPosition(), pad.GetNet())
        for number, pad in adjacent.items()
    }

    for pad in custom.values():
        footprint.Delete(pad)
    for pad in adjacent.values():
        layers = set(pad.GetLayerSet().Seq())
        size = (round(pcbnew.ToMM(pad.GetSize().x), 3), round(pcbnew.ToMM(pad.GetSize().y), 3))
        if layers == {pcbnew.F_Cu} and size == (0.1, 0.1):
            raise RuntimeError("JLC DFM round 3 has already been applied")
        else:
            pad.SetLayerSet(layer_set(pcbnew.F_Paste))
            pad.SetLocalSolderMaskMargin(mm(0.02))
            pad.SetNumber("")
            pad.SetNetCode(0)

    # Paste apertures stay separate and vendor-sized. Copper/mask is continuous
    # only across contacts that are all GND, eliminating fragile same-net slivers.
    add_end_union(footprint, "1", union_data["1"][0], union_data["1"][1], "lower")
    add_end_union(footprint, "75", union_data["75"][0], union_data["75"][1], "upper")
    add_logical_anchor(footprint, "3", adjacent_data["3"][0], adjacent_data["3"][1])
    add_logical_anchor(footprint, "73", adjacent_data["73"][0], adjacent_data["73"][1])


def set_compensation_mask_margin(board):
    for reference in ("CCOMP1", "RCOMP1"):
        footprint = board.FindFootprintByReference(reference)
        if footprint is None:
            raise RuntimeError(f"Missing {reference}")
        pads = list(footprint.Pads())
        if len(pads) != 2:
            raise RuntimeError(f"Expected two pads on {reference}, found {len(pads)}")
        for pad in pads:
            pad.SetLocalSolderMaskMargin(mm(0.02))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--update-library", action="store_true")
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    j2 = board.FindFootprintByReference("J2")
    if j2 is None:
        raise RuntimeError("J2 is missing")
    convert_j2(j2)
    set_compensation_mask_margin(board)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    input_path = args.input.resolve()
    output_path = args.output.resolve()
    if input_path == output_path:
        temporary = output_path.with_suffix(".round3.tmp.kicad_pcb")
        pcbnew.SaveBoard(str(temporary), board)
        temporary.replace(output_path)
    else:
        pcbnew.SaveBoard(str(output_path), board)

    if args.update_library:
        footprint = pcbnew.FootprintLoad(str(LIBRARY_DIR.resolve()), J2_LIBRARY_NAME)
        if footprint is None:
            raise RuntimeError("Cannot load the production J2 footprint")
        convert_j2(footprint)
        pcbnew.FootprintSave(str(LIBRARY_DIR.resolve()), footprint)

    print("PASS: applied JLC DFM correction round 3")


if __name__ == "__main__":
    main()
