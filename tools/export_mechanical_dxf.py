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
    # Sharp3D rejects hand-rolled minimal DXF but opens the original full
    # AutoCAD export (commit 9935474).  Keep that file as a skeleton
    # (tools/mechanical_dxf_template.dxf) and only regenerate the ENTITIES
    # section from the current board, splicing between the template's BLOCKS
    # ENDSEC and the OBJECTS section.
    template = Path(__file__).resolve().parent / "mechanical_dxf_template.dxf"
    tpl = template.read_text(encoding="utf-8").splitlines()
    obj_sec = next(j for j in range(len(tpl)) if tpl[j].strip() == "0" and tpl[j+1].strip() == "SECTION"
                   and tpl[j+3].strip() == "OBJECTS")
    blk_end = max(i for i in range(obj_sec) if tpl[i].strip() == "0" and tpl[i+1].strip() == "ENDSEC")
    def put(code, value):
        ENT.append(f"{code:>3}")
        ENT.append(str(value) if not isinstance(value, int) else f"{value:>6}")
    # Emit entities inside a proper ENTITIES section: the template stops after
    # BLOCKS' ENDSEC, so the section header has to come from us.
    ENT = ["  0", "SECTION", "  2", "ENTITIES"]; h = 0x580  # 0x570-0x572 = layer records
    for item in board.GetDrawings():
        if item.GetLayer() != pcbnew.Edge_Cuts: continue
        if item.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            a, b = xy(item.GetStart()), xy(item.GetEnd()); h += 1
            put(0,"LINE"); put(5,f"{h:X}"); put(330,"1F"); put(100,"AcDbEntity"); put(8,"OUTLINE")
            put(6,"Continuous"); put(370,40); put(100,"AcDbLine")
            put(10,f"{a[0]:.6f}"); put(20,f"{-a[1]:.6f}"); put(30,"0.0")
            put(11,f"{b[0]:.6f}"); put(21,f"{-b[1]:.6f}"); put(31,"0.0")
        elif item.GetShape() == pcbnew.SHAPE_T_ARC:
            c, a, b = xy(item.GetCenter()), xy(item.GetStart()), xy(item.GetEnd()); h += 1
            ang = lambda p: math.degrees(math.atan2(-(p[1]-c[1]), p[0]-c[0])) % 360
            # DXF always sweeps CCW from 50 -> 51, and negating Y inverts
            # handedness.  A CCW KiCad arc therefore has to be emitted with
            # its endpoints swapped, otherwise the complementary arc is
            # drawn (a 90deg fillet renders as 270deg and the outline breaks).
            p0, p1 = (b, a) if not item.IsClockwiseArc() else (a, b)
            put(0,"ARC"); put(5,f"{h:X}"); put(330,"1F"); put(100,"AcDbEntity"); put(8,"OUTLINE")
            # ARC inherits the CIRCLE entity in the R2000+ DXF schema.  Some
            # tolerant readers accept center/radius directly under AcDbArc,
            # but Shapr3D drops those malformed arcs and leaves an open sketch.
            put(6,"Continuous"); put(370,40); put(100,"AcDbCircle")
            put(10,f"{c[0]:.6f}"); put(20,f"{-c[1]:.6f}"); put(30,"0.0")
            put(40,f"{mm(item.GetRadius()):.6f}"); put(100,"AcDbArc")
            put(50,f"{ang(p0):.6f}"); put(51,f"{ang(p1):.6f}")
        else: raise SystemExit(f"Unsupported Edge.Cuts shape: {item.GetShapeStr()}")
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        for pad in fp.Pads():
            drill = pad.GetDrillSize()
            if drill.x <= 0 or drill.y <= 0: continue
            if not (ref in {"H3", "H4", "H5"} or (ref == "J2" and pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH)): continue
            if drill.x != drill.y: raise SystemExit(f"Round hole required for DXF: {ref}")
            lay = "NPTH" if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH else "PTH"
            c = xy(pad.GetPosition()); h += 1
            put(0,"CIRCLE"); put(5,f"{h:X}"); put(330,"1F"); put(100,"AcDbEntity"); put(8,lay)
            put(6,"Continuous"); put(370,40); put(100,"AcDbCircle")
            put(10,f"{c[0]:.6f}"); put(20,f"{-c[1]:.6f}"); put(30,"0.0")
            put(40,f"{mm(drill.x)/2:.6f}")
    ENT += ["  0", "ENDSEC"]
    out = tpl[:blk_end+2] + ENT + tpl[obj_sec:]
    # $HANDSEED must be above every handle we just emitted.  Note this
    # AutoCAD export records it as 9/$HANDSEED, 5/<hex>, so the value is two
    # lines down -- patching the wrong line breaks code/value parity.
    hi = next(i for i, line in enumerate(out) if line.strip() == "$HANDSEED")
    assert out[hi+1].strip() == "5", f"unexpected $HANDSEED layout: {out[hi+1]!r}"
    out[hi+2] = f"{h+1:X}"
    args.dxf.write_bytes(("\r\n".join(out) + "\r\n").encode("utf-8"))
    print(f"mechanical-dxf: wrote {args.dxf} from {template.name} ({(len(ENT)-6)//2} group-codes, last handle 0x{h:X}, HANDSEED 0x{h+1:X})")


if __name__ == "__main__": main()
