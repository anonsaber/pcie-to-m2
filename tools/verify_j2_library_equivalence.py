#!/usr/bin/env python3
"""J2 封装库 ↔ 板内嵌副本 等价回归检查。

背景（2026-09-15 独立审计 P2）：.kicad_mod 库文件里的焊盘角是**相对角**（相对封装本体），
而 .kicad_pcb 里内嵌封装副本的焊盘角是**绝对角**（= 相对角 + 封装放置旋转）。
本工程 J2 放置于 (25.35,14) rot 90，若库文件误把绝对角 90 写进相对角，
则按同一姿态重放时会叠成 180°，0.5 mm 排列轴上的焊盘长边互相重叠
→ pad 5/7（PER3_N/PER3_P）实铜短接 0.31497 mm²，而当前板与 Gerber 不受影响。

本脚本用 KiCad 自己的封装加载器把库封装放到与板上 J2 相同的位置/角度，
逐焊盘比较角度、全局位置与 F.Cu 铜多边形，并单独检查 pad 5/7 是否重叠。

用法：
    PCIE_M2_KICAD_PYTHON=1 python3 tools/verify_j2_library_equivalence.py
退出码 0 = PASS。
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOARD = os.path.join(REPO, "PCIe_to_M2.kicad_pcb")
LIB_DIR = os.path.join(REPO, "libraries", "Production.pretty")
LIB_NAME = "UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195"
TOL_MM2 = 1e-9

if not os.environ.get("PCIE_M2_KICAD_PYTHON"):
    sys.path.insert(0, "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/lib/python3.9/site-packages")
import pcbnew  # noqa: E402

fails = []


def check(ok, msg):
    print(("  PASS  " if ok else "  FAIL  ") + msg)
    if not ok:
        fails.append(msg)


def poly(pad, layer=pcbnew.F_Cu):
    sp = pcbnew.SHAPE_POLY_SET()
    pad.TransformShapeToPolygon(sp, layer, 0, pcbnew.FromMM(0.0005), pcbnew.ERROR_INSIDE)
    return sp


def area_mm2(sp):
    return sp.Area() / 1e12


def diff_area_mm2(a, b):
    c = pcbnew.SHAPE_POLY_SET(a)
    c.BooleanSubtract(b)
    d = pcbnew.SHAPE_POLY_SET(b)
    d.BooleanSubtract(a)
    return area_mm2(c) + area_mm2(d)


def overlap_mm2(a, b):
    c = pcbnew.SHAPE_POLY_SET(a)
    c.BooleanIntersection(b)
    return area_mm2(c)


def main():
    board = pcbnew.LoadBoard(BOARD)
    j2 = [f for f in board.GetFootprints() if f.GetReference() == "J2"]
    check(len(j2) == 1, "board contains footprint J2")
    j2 = j2[0]
    lib = pcbnew.FootprintLoad(LIB_DIR, LIB_NAME)
    check(lib is not None, "library footprint '%s' loads from Production.pretty" % LIB_NAME)
    if lib is None or not j2:
        return 1
    lib.SetPosition(j2.GetPosition())
    lib.SetOrientationDegrees(j2.GetOrientationDegrees())
    print("  info  J2 pose = (%s) rot %s deg" % (pcbnew.ToMM(j2.GetPosition().x), j2.GetOrientationDegrees()))

    board_pads = {p.GetNumber(): p for p in j2.Pads()}
    lib_pads = {p.GetNumber(): p for p in lib.Pads()}
    check(set(board_pads) == set(lib_pads), "pad set identical (%d pads)" % len(board_pads))

    # 1. 角度与全局位置
    ang_bad, pos_bad = [], []
    for num, p in sorted(board_pads.items()):
        q = lib_pads.get(num)
        if q is None:
            continue
        a1 = p.GetOrientationDegrees() % 360.0
        a2 = q.GetOrientationDegrees() % 360.0
        if abs(a1 - a2) > 1e-6:
            ang_bad.append((num, a1, a2))
        if p.GetPosition() != q.GetPosition():
            pos_bad.append(num)
    check(not ang_bad, "all pad angles equal after identical placement (%d mismatch)" % len(ang_bad))
    for num, a1, a2 in ang_bad[:6]:
        print("        pad %s: board %s vs library %s" % (num, a1, a2))
    check(not pos_bad, "all pad global positions equal (%d mismatch)" % len(pos_bad))

    # 2. 铜多边形逐焊盘等价
    bad = []
    for num, p in sorted(board_pads.items()):
        q = lib_pads.get(num)
        if q is None:
            continue
        d = diff_area_mm2(poly(p), poly(q))
        if d > TOL_MM2:
            bad.append((num, d))
    check(not bad, "all pad F.Cu polygons equivalent (max symmetric diff <= %g mm^2, %d bad)"
          % (TOL_MM2, len(bad)))
    for num, d in bad[:6]:
        print("        pad %s: symmetric diff %g mm^2" % (num, d))

    # 3. 重点：pad 5/7 (PER3_N / PER3_P) 不得重叠
    for tag, fp in (("board", j2), ("library-reload", lib)):
        p5 = fp.FindPadByNumber("5")
        p7 = fp.FindPadByNumber("7")
        ov = overlap_mm2(poly(p5), poly(p7)) if (p5 and p7) else float("nan")
        check(ov <= TOL_MM2, "%s: pad 5/7 copper overlap = %.6f mm^2 (must be ~0)" % (tag, ov))

    # 4. 端固定焊盘方向：长轴须落在排列轴（0.3 mm 宽）上
    for tag, fp in (("board", j2), ("library-reload", lib)):
        p5 = fp.FindPadByNumber("5")
        bb = p5.GetBoundingBox()
        wx = pcbnew.ToMM(bb.GetWidth())
        wy = pcbnew.ToMM(bb.GetHeight())
        check(abs(wx - 1.55) < 1e-4 and abs(wy - 0.30) < 1e-4,
              "%s: pad 5 bbox = %.4f x %.4f mm (expect 1.5500 x 0.3000)" % (tag, wx, wy))

    print()
    if fails:
        print("j2-library-equivalence: FAIL (%d)" % len(fails))
        return 1
    print("j2-library-equivalence: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
