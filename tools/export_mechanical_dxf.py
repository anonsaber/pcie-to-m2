#!/usr/bin/env python3
"""Export authoritative PCB outline and selected mechanical holes to DXF."""

from pathlib import Path
import argparse, math, os, sys

ROOT = Path("/Applications/KiCad/KiCad.app/Contents")
PYTHON = ROOT / "Frameworks/Python.framework/Versions/3.9/bin/python3.9"
SITE = ROOT / "Frameworks/Python.framework/Versions/3.9/lib/python3.9/site-packages"
if os.environ.get("PCIE_M2_KICAD_PYTHON") != "1":
    os.execve(str(PYTHON), [str(PYTHON), *sys.argv], dict(os.environ, PCIE_M2_KICAD_PYTHON="1"))
sys.path.insert(0, str(SITE))
import pcbnew  # noqa: E402


def mm(value): return pcbnew.ToMM(value)
def xy(value): return mm(value.x), mm(value.y)
def pairs(*items): return [str(value) for item in items for value in item]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pcb", nargs="?", type=Path, default=Path("PCIe_to_M2.kicad_pcb"))
    parser.add_argument("dxf", nargs="?", type=Path, default=Path("SPEC-PCIE-to-M.2.dxf"))
    args = parser.parse_args(); board = pcbnew.LoadBoard(str(args.pcb.resolve()))
    out = pairs((0,"SECTION"),(2,"HEADER"),(9,"$ACADVER"),(1,"AC1018"),(9,"$INSUNITS"),(70,4),(0,"ENDSEC"),(0,"SECTION"),(2,"ENTITIES"))
    for item in board.GetDrawings():
        if item.GetLayer() != pcbnew.Edge_Cuts: continue
        if item.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            a, b = xy(item.GetStart()), xy(item.GetEnd())
            out += pairs((0,"LINE"),(8,"OUTLINE"),(10,f"{a[0]:.6f}"),(20,f"{-a[1]:.6f}"),(11,f"{b[0]:.6f}"),(21,f"{-b[1]:.6f}"))
        elif item.GetShape() == pcbnew.SHAPE_T_ARC:
            c, a, b = xy(item.GetCenter()), xy(item.GetStart()), xy(item.GetEnd())
            angle = lambda p: math.degrees(math.atan2(-(p[1]-c[1]), p[0]-c[0])) % 360
            out += pairs((0,"ARC"),(8,"OUTLINE"),(10,f"{c[0]:.6f}"),(20,f"{-c[1]:.6f}"),(40,f"{mm(item.GetRadius()):.6f}"),(50,f"{angle(a):.6f}"),(51,f"{angle(b):.6f}"))
        else: raise SystemExit(f"Unsupported Edge.Cuts shape: {item.GetShapeStr()}")
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        for pad in fp.Pads():
            drill = pad.GetDrillSize()
            if drill.x <= 0 or drill.y <= 0: continue
            if not (ref in {"H3", "H4", "H5"} or (ref == "J2" and pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH)): continue
            if drill.x != drill.y: raise SystemExit(f"Round hole required for DXF: {ref}")
            layer, center = ("NPTH" if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH else "PTH"), xy(pad.GetPosition())
            out += pairs((0,"CIRCLE"),(8,layer),(10,f"{center[0]:.6f}"),(20,f"{-center[1]:.6f}"),(40,f"{mm(drill.x)/2:.6f}"))
    out += pairs((0,"ENDSEC"),(0,"EOF")); args.dxf.write_text("\n".join(out)+"\n")
    print(f"mechanical-dxf: wrote {args.dxf}")


if __name__ == "__main__": main()
