#!/usr/bin/env python3
"""第五轮审计③ V-LIB：18 个新转存封装 + 5 个既有本地封装的「板内 vs 库重放」等价检查。
对每个目标封装，用 KiCad 封装加载器从库重放到板内同位置/同角度，逐焊盘比较
角度、全局位置、F.Cu 铜多边形对称差面积。期望全 0（库与板内几何逐位等价）。
"""
import os, sys
from pathlib import Path
REPO = str(Path(__file__).resolve().parents[1])
BOARD = os.path.join(REPO, "PCIe_to_M2.kicad_pcb")
TOL = 1e-7

from kicad_runtime import ensure_pcbnew

ensure_pcbnew()
import pcbnew  # noqa
if sys.platform == "darwin" or os.environ.get("DISPLAY"):
    import wx  # noqa
    _wx_app = wx.App(False)

# 目标：18 个新转存（Production:PCIE_M2_<REF>@20260916）+ 5 个既有本地封装
NEW_18 = ["C1","C2","C3","C4","CIN1","CIN2","COUT1","COUT2","CBOOT1","CCOMP1","CSS1",
          "RACT1","RFB1","RFB2","RCOMP1","REN1","RPEDET1","DACT1"]
EXISTING = [("H3","Custom.pretty","M2_2260_standoff_GND_H3"),
            ("H4","Custom.pretty","M3_NPTH_3.4mm"),
            ("H5","Custom.pretty","M3_NPTH_3.4mm"),
            ("J1","Production.pretty","PCIe_x8_mech_x4_active_edge_candidate"),
            ("U1","Production.pretty","RT8296AHZSP_SOP8_EP_Option1_JLC_C259730"),
            ("L1","Production.pretty","L_CKST0605_7p5x6p6_JLC_C3002649"),
            ("J2","Production.pretty","UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195")]

def poly(pad, layer=pcbnew.F_Cu):
    sp = pcbnew.SHAPE_POLY_SET()
    pad.TransformShapeToPolygon(sp, layer, 0, pcbnew.FromMM(0.0005), pcbnew.ERROR_INSIDE)
    return sp

def area_mm2(sp): return sp.Area() / 1e12

def diff_mm2(a, b):
    c = pcbnew.SHAPE_POLY_SET(a); c.BooleanSubtract(b)
    d = pcbnew.SHAPE_POLY_SET(b); d.BooleanSubtract(a)
    return area_mm2(c) + area_mm2(d)

fails = []
def check(ok, msg):
    print(("  PASS  " if ok else "  FAIL  ") + msg)
    if not ok: fails.append(msg)

board = pcbnew.LoadBoard(BOARD)
bmap = {f.GetReference(): f for f in board.GetFootprints()}

def test(ref, lib_dir, lib_name):
    print("== %s  lib=%s/%s ==" % (ref, lib_dir, lib_name))
    fp = bmap.get(ref)
    check(fp is not None, "board contains %s" % ref)
    lib = pcbnew.FootprintLoad(os.path.join(REPO, "libraries", lib_dir), lib_name)
    check(lib is not None, "library loads '%s' from %s" % (lib_name, lib_dir))
    if lib is None or fp is None: return
    lib.SetPosition(fp.GetPosition())
    lib.SetOrientationDegrees(fp.GetOrientationDegrees())
    bp = {p.GetNumber(): p for p in fp.Pads()}
    lp = {p.GetNumber(): p for p in lib.Pads()}
    check(set(bp) == set(lp), "pad set identical (%d pads)" % len(bp))
    ang_bad = []; pos_bad = []; geom_bad = []
    for n, p in sorted(bp.items()):
        q = lp.get(n)
        if q is None: continue
        if abs((p.GetOrientationDegrees() % 360.0) - (q.GetOrientationDegrees() % 360.0)) > 1e-6:
            ang_bad.append((n, p.GetOrientationDegrees(), q.GetOrientationDegrees()))
        if p.GetPosition() != q.GetPosition(): pos_bad.append(n)
        d = diff_mm2(poly(p), poly(q))
        if d > TOL: geom_bad.append((n, d))
    check(not ang_bad, "pad angles equal (%d bad)" % len(ang_bad))
    check(not pos_bad, "pad positions equal (%d bad)" % len(pos_bad))
    check(not geom_bad, "pad F.Cu polygons equivalent (<= %g mm^2, %d bad)" % (TOL, len(geom_bad)))
    for n, d in geom_bad[:5]:
        print("        pad %s: symdiff %g mm^2" % (n, d))

for ref in NEW_18:
    test(ref, "Production.pretty", "PCIE_M2_%s@20260916" % ref)
for ref, ld, ln in EXISTING:
    test(ref, ld, ln)

print("\n==== %s (fails=%d) ====" % ("PASS" if not fails else "FAIL", len(fails)))
sys.exit(1 if fails else 0)
