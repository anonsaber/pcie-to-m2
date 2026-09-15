#!/usr/bin/env python3
"""独立复核：J2 库焊盘角 90° 修复 + 本地库同类缺陷扩展扫描。

任务 01a0a3cb（2026-09-15，Copper 独立复核）。本脚本**不调用**
`tools/verify_j2_library_equivalence.py`，自建比较口径：

方法 A（KiCad API 等价比较，逐层正确）
  用 `FootprintLoad()` 把库封装放到与板上实例相同的姿态后，逐焊盘比较
  ① 绝对角 ② 全局位置 ③ 尺寸/形状/属性/钻孔/阻焊余量/钢网余量
  ④ **层归属** `GetLayerSet()` ⑤ F.Cu 有效多边形对称差；
  再逐层（F.Cu / F.Mask / F.Paste / F.SilkS / F.Fab / Edge.Cuts …）比较
  **封装级图形**（footprint-level graphics）的并集多边形对称差。

  ⚠ 方法学要点：`pad.TransformShapeToPolygon(sp, layer, ...)` 与
  `pad.GetEffectivePolygon(layer)` 对焊盘**不按层过滤**（传 F.Cu / F.Mask /
  F.Paste / B.Cu 得到同一形状）。因此"逐层一致"不能靠对同一焊盘重复取三个层
  的多边形来断言，必须比较 ①层归属 ②阻焊/钢网余量 ③封装级图形。

方法 B（独立交叉校验，不依赖 SHAPE_POLY_SET 布尔运算）
  抽出焊盘多边形轮廓点，用纯 Python 网格扫描法重算 pad5/pad7 重叠面积，
  与 A 对照，并与解析预期 (1.55-0.5001)*0.30 = 0.314970 mm^2 核对。

方法 C（放置无关的同类缺陷扫描）
  每个本地库封装在 0/90/180/270 姿态下重放，统计**同一铜层**上任意两焊盘的
  铜重叠面积最大值。角度错位会让相邻焊盘压叠，故该判据与板上姿态无关，
  可用于没有板内副本的库封装。

方法 D（静态角度分布）
  焊盘相对角分布；"绝对角污染"签名为单个非零角支配多数焊盘。

用法：
    PCIE_M2_KICAD_PYTHON=1 python3 <this script> [--lib <alternate .pretty>]
"""
import argparse
import collections
import os
import sys

REPO = "/home/okabe/Repo/pcie-to-m2"
BOARD = os.path.join(REPO, "PCIe_to_M2.kicad_pcb")
LOCAL_LIBS = {
    "Production": os.path.join(REPO, "libraries", "Production.pretty"),
    "Custom": os.path.join(REPO, "libraries", "Custom.pretty"),
}
J2_LIB = "UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195"
TOL_MM2 = 1e-9
MAX_ERR = 0.0002  # mm

if not os.environ.get("PCIE_M2_KICAD_PYTHON"):
    sys.path.insert(0, "/Applications/KiCad/KiCad.app/Contents/Frameworks/"
                       "Python.framework/Versions/3.9/lib/python3.9/site-packages")
import pcbnew  # noqa: E402

GRAPHIC_LAYERS = [("F.Cu", pcbnew.F_Cu), ("F.Mask", pcbnew.F_Mask),
                  ("F.Paste", pcbnew.F_Paste), ("F.SilkS", pcbnew.F_SilkS),
                  ("F.Fab", pcbnew.F_Fab), ("F.Courtyard", pcbnew.F_CrtYd),
                  ("Edge.Cuts", pcbnew.Edge_Cuts),
                  ("B.Cu", pcbnew.B_Cu), ("B.Mask", pcbnew.B_Mask),
                  ("B.Paste", pcbnew.B_Paste), ("B.SilkS", pcbnew.B_SilkS),
                  ("B.Fab", pcbnew.B_Fab), ("B.Courtyard", pcbnew.B_CrtYd),
                  ("Cmts.User", pcbnew.Cmts_User)]


# ---------------------------------------------------------------- geometry
def pad_poly(pad, layer=pcbnew.F_Cu):
    """Effective pad polygon. NOTE: this API is layer-agnostic for pads."""
    return pad.GetEffectivePolygon(layer)


def area_mm2(sp):
    return sp.Area() / 1e12


def sym_diff_mm2(a, b):
    c = pcbnew.SHAPE_POLY_SET(a)
    c.BooleanSubtract(b)
    d = pcbnew.SHAPE_POLY_SET(b)
    d.BooleanSubtract(a)
    return area_mm2(c) + area_mm2(d)


def inter_mm2(a, b):
    c = pcbnew.SHAPE_POLY_SET(a)
    c.BooleanIntersection(b)
    return area_mm2(c)


def bbox_mm(sp):
    b = sp.BBox()
    return pcbnew.ToMM(b.GetWidth()), pcbnew.ToMM(b.GetHeight())


def outlines_mm(sp):
    polys = []
    for i in range(sp.OutlineCount()):
        chain = sp.Outline(i)
        polys.append([(pcbnew.ToMM(chain.CPoint(j).x), pcbnew.ToMM(chain.CPoint(j).y))
                      for j in range(chain.PointCount())])
    return polys


def point_in_polys(x, y, polys):
    inside = False
    for pts in polys:
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 > y) != (y2 > y):
                if x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                    inside = not inside
    return inside


def grid_overlap_mm2(polys_a, polys_b, step=0.002):
    allp = polys_a + polys_b
    xs = [p[0] for poly in allp for p in poly]
    ys = [p[1] for poly in allp for p in poly]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
    hits = 0
    for i in range(nx):
        x = x0 + (i + 0.5) * step
        for j in range(ny):
            y = y0 + (j + 0.5) * step
            if point_in_polys(x, y, polys_a) and point_in_polys(x, y, polys_b):
                hits += 1
    return hits * step * step


def layer_graphics_poly(fp, layer):
    """Union polygon of all footprint-level graphic items on `layer`."""
    acc = pcbnew.SHAPE_POLY_SET()
    for g in fp.GraphicalItems():
        if g.GetLayer() != layer:
            continue
        sp = pcbnew.SHAPE_POLY_SET()
        g.TransformShapeToPolygon(sp, layer, 0, pcbnew.FromMM(MAX_ERR), pcbnew.ERROR_INSIDE)
        acc.BooleanAdd(sp)
    return acc


def layer_graphics_stats(fp, layer):
    n = sum(1 for g in fp.GraphicalItems() if g.GetLayer() == layer)
    sp = layer_graphics_poly(fp, layer)
    return n, sp


# ---------------------------------------------------------------- comparison
def pad_signature(p):
    return {
        "pos": (p.GetPosition().x, p.GetPosition().y),
        "size": (p.GetSize().x, p.GetSize().y),
        "shape": int(p.GetShape()),
        "attr": int(p.GetAttribute()),
        "rot": round(p.GetOrientationDegrees() % 360.0, 6),
        "layers": p.GetLayerSet().FmtHex(),
        "mask_margin": p.GetLocalSolderMaskMargin(),
        "paste_margin": p.GetLocalSolderPasteMargin(),
        "drill": (p.GetDrillSize().x, p.GetDrillSize().y),
        "offset": (p.GetOffset().x, p.GetOffset().y),
    }


SIG_TEXT = {"shape": "形状", "attr": "属性", "layers": "层归属",
            "mask_margin": "阻焊余量", "paste_margin": "钢网余量",
            "drill": "钻孔", "offset": "偏移"}


def pad_map(fp):
    return {p.GetNumber(): p for p in fp.Pads() if p.GetNumber()}


def placed_lib_footprint(libdir, name, ref_fp):
    fp = pcbnew.FootprintLoad(libdir, name)
    if fp is None:
        return None
    fp.SetPosition(ref_fp.GetPosition())
    fp.SetOrientationDegrees(ref_fp.GetOrientationDegrees())
    return fp


def compare_footprint(board_fp, lib_fp):
    bp, lp = pad_map(board_fp), pad_map(lib_fp)
    res = {"pads_board": len(bp), "pads_lib": len(lp),
           "padset_equal": set(bp) == set(lp),
           "angle_mismatch": [], "pos_mismatch": [],
           "sig_mismatch": collections.defaultdict(list),
           "cu_max": 0.0, "cu_bad": [], "graphics": {}}
    for num in sorted(set(bp) & set(lp)):
        sa, sb = pad_signature(bp[num]), pad_signature(lp[num])
        d = (sb["rot"] - sa["rot"]) % 360.0
        if min(d, 360.0 - d) > 1e-6:
            res["angle_mismatch"].append((num, sa["rot"], sb["rot"], d if d < 180 else d - 360))
        if sa["pos"] != sb["pos"]:
            res["pos_mismatch"].append((num,
                                        pcbnew.ToMM(sb["pos"][0] - sa["pos"][0]),
                                        pcbnew.ToMM(sb["pos"][1] - sa["pos"][1])))
        for k in sa:
            if k in ("rot", "pos"):
                continue
            if sa[k] != sb[k]:
                res["sig_mismatch"][k].append((num, str(sa[k]), str(sb[k])))
        cu = sym_diff_mm2(pad_poly(bp[num]), pad_poly(lp[num]))
        if cu > res["cu_max"]:
            res["cu_max"] = cu
        if cu > TOL_MM2:
            res["cu_bad"].append((num, cu))
    for lname, lay in GRAPHIC_LAYERS:
        nb, pb = layer_graphics_stats(board_fp, lay)
        nl, pl = layer_graphics_stats(lib_fp, lay)
        res["graphics"][lname] = {"n_board": nb, "n_lib": nl,
                                  "symdiff": sym_diff_mm2(pb, pl)}
    return res


def max_intra_overlap_mm2(fp, layer=pcbnew.F_Cu):
    """Max copper overlap between any two pads of the SAME footprint on `layer`.

    Placement-independent defect flag.  Pads not on the layer (front/back pads of
    edge connectors, which legitimately share XY) are excluded.
    """
    pads = [p for p in fp.Pads()
            if p.IsOnLayer(layer) and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH]
    polys = [pad_poly(p, layer) for p in pads]
    worst, pair = 0.0, None
    for i in range(len(pads)):
        for j in range(i + 1, len(pads)):
            ov = inter_mm2(polys[i], polys[j])
            if ov > worst:
                worst, pair = ov, (pads[i], pads[j])
    return worst, pair


def describe_pair(p):
    return "%s(pos %.4f,%.4f size %.3f x %.3f rot %.1f)" % (
        p.GetNumber(), pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y),
        pcbnew.ToMM(p.GetSize().x), pcbnew.ToMM(p.GetSize().y), p.GetOrientationDegrees())


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lib", help="alternate .pretty dir overriding Production")
    args = ap.parse_args()

    board = pcbnew.LoadBoard(BOARD)
    fps = list(board.GetFootprints())
    j2 = [f for f in fps if f.GetReference() == "J2"][0]
    print("== board: %d footprints; J2 pose = (%.4f, %.4f) rot %s deg"
          % (len(fps), pcbnew.ToMM(j2.GetPosition().x), pcbnew.ToMM(j2.GetPosition().y),
             j2.GetOrientationDegrees()))

    prod = args.lib or LOCAL_LIBS["Production"]

    print("\n== A. J2 库 ↔ 板内嵌副本 等价比较 ==")
    lib_j2 = placed_lib_footprint(prod, J2_LIB, j2)
    if lib_j2 is None:
        print("  FATAL: cannot load library footprint from %s" % prod)
        return 2
    r = compare_footprint(j2, lib_j2)
    print("  pads: board=%d lib=%d padset_equal=%s" % (r["pads_board"], r["pads_lib"],
                                                       r["padset_equal"]))
    print("  角度不匹配: %d" % len(r["angle_mismatch"]))
    for num, a1, a2, d in r["angle_mismatch"][:8]:
        print("      pad %-3s board=%9.3f lib=%9.3f delta=%7.3f" % (num, a1, a2, d))
    print("  位置不匹配: %d" % len(r["pos_mismatch"]))
    for num, dx, dy in r["pos_mismatch"][:8]:
        print("      pad %-3s d=(%.6f, %.6f) mm" % (num, dx, dy))
    print("  焊盘签名不匹配（尺寸/形状/属性/层归属/余量/钻孔/偏移）: %s"
          % (dict((SIG_TEXT.get(k, k), len(v)) for k, v in r["sig_mismatch"].items()) or "无"))
    for k, v in r["sig_mismatch"].items():
        for num, a, b in v[:6]:
            print("      %-6s pad %-3s board=%s lib=%s" % (SIG_TEXT.get(k, k), num, a, b))
    print("  F.Cu 有效多边形最大对称差 = %.9f mm^2 ; 超阈值焊盘 %d"
          % (r["cu_max"], len(r["cu_bad"])))
    for num, v in r["cu_bad"][:6]:
        print("      pad %-3s %g mm^2" % (num, v))
    print("  逐层封装图形（数量 board/lib, 并集对称差 mm^2）:")
    for lname, d in r["graphics"].items():
        if d["n_board"] or d["n_lib"]:
            print("      %-9s n=%2d/%-2d symdiff=%.9f%s"
                  % (lname, d["n_board"], d["n_lib"], d["symdiff"],
                     "" if d["symdiff"] <= TOL_MM2 else "   <== 不一致"))

    print("\n== A2. pad 5 / pad 7（PER3_N / PER3_P）铜重叠 + 独立交叉校验 ==")
    for tag, fp in (("board", j2), ("library-reload", lib_j2)):
        p5, p7 = fp.FindPadByNumber("5"), fp.FindPadByNumber("7")
        a5, a7 = pad_poly(p5), pad_poly(p7)
        print("  %-15s bool=%.6f mm^2 | grid=%.6f mm^2 | pad5 bbox=%.4f x %.4f | pad5 rot=%.1f"
              % (tag, inter_mm2(a5, a7), grid_overlap_mm2(outlines_mm(a5), outlines_mm(a7)),
                 bbox_mm(a5)[0], bbox_mm(a5)[1], p5.GetOrientationDegrees()))
    print("  解析预期（+90° 错位时）: (1.55-0.5001)*0.30 = %.6f mm^2" % ((1.55 - 0.5001) * 0.30))

    print("\n== A3. 端固定焊盘 pad 1 / pad 75：逐层归属 + 余量 + 封装级钢网图形 ==")
    for num in ("1", "75"):
        pb, pl = j2.FindPadByNumber(num), lib_j2.FindPadByNumber(num)
        for tag, p in (("board", pb), ("lib", pl)):
            print("  pad %-3s %-6s layers=%-10s mask_margin=%s paste_margin=%s F.Cu bbox=%.4f x %.4f"
                  % (num, tag, p.GetLayerSet().FmtHex()[-6:], p.GetLocalSolderMaskMargin(),
                     p.GetLocalSolderPasteMargin(), bbox_mm(pad_poly(p))[0], bbox_mm(pad_poly(p))[1]))
        print("      F.Cu symdiff = %.9f mm^2" % sym_diff_mm2(pad_poly(pb), pad_poly(pl)))
    print("  封装级 F.Paste 图形矩形（本工程 09-14 整改目标）：")
    for tag, fp in (("board", j2), ("lib", lib_j2)):
        for g in fp.GraphicalItems():
            if g.GetLayer() != pcbnew.F_Paste:
                continue
            print("      %-6s rect (%.4f,%.4f)-(%.4f,%.4f)  %.4f x %.4f"
                  % (tag, pcbnew.ToMM(g.GetStart().x), pcbnew.ToMM(g.GetStart().y),
                     pcbnew.ToMM(g.GetEnd().x), pcbnew.ToMM(g.GetEnd().y),
                     abs(pcbnew.ToMM(g.GetEnd().x - g.GetStart().x)),
                     abs(pcbnew.ToMM(g.GetEnd().y - g.GetStart().y))))

    print("\n== B. 本地库扩展扫描 ==")
    by_lib = collections.defaultdict(list)
    for f in fps:
        fpid = f.GetFPID()
        if str(fpid.GetLibNickname()) in LOCAL_LIBS:
            by_lib[(str(fpid.GetLibNickname()), str(fpid.GetLibItemName()))].append(f)

    print("\n  -- B1. 板内已放置的本地库封装：库重放 vs 板内副本 --")
    for (nick, name), insts in sorted(by_lib.items()):
        for inst in insts:
            lf = placed_lib_footprint(LOCAL_LIBS[nick], name, inst)
            if lf is None:
                print("  %-11s %-52s ref=%-4s LOAD-FAIL" % (nick, name, inst.GetReference()))
                continue
            rr = compare_footprint(inst, lf)
            gdiff = [(k, v["symdiff"]) for k, v in rr["graphics"].items()
                     if v["symdiff"] > TOL_MM2]
            print("  %-11s %-50s ref=%-4s angmis=%-2d posmis=%-2d sigmis=%-2d Cu=%.9f gfx_bad=%s"
                  % (nick, name, inst.GetReference(), len(rr["angle_mismatch"]),
                     len(rr["pos_mismatch"]), len(rr["sig_mismatch"]), rr["cu_max"],
                     gdiff or "none"))
            if rr["angle_mismatch"]:
                for num, a1, a2, d in rr["angle_mismatch"][:5]:
                    print("        pad %-3s board=%9.3f lib=%9.3f delta=%7.3f" % (num, a1, a2, d))
            for k, v in rr["sig_mismatch"].items():
                for num, a, b in v[:5]:
                    print("        %-6s pad %-3s board=%s lib=%s" % (SIG_TEXT.get(k, k), num, a, b))
            for k, d in gdiff:
                print("        层 %-9s 对称差 %.6f mm^2" % (k, d))

    print("\n  -- B2. 全部本地库封装：四姿态同层焊盘互相重叠（放置无关） --")
    libs = dict(LOCAL_LIBS)
    if args.lib:
        libs["Production"] = args.lib
    flagged = []
    for nick, libdir in sorted(libs.items()):
        for fn in sorted(os.listdir(libdir)):
            if not fn.endswith(".kicad_mod"):
                continue
            item = fn[:-len(".kicad_mod")]
            fp = pcbnew.FootprintLoad(libdir, item)
            if fp is None:
                print("  %-11s %-52s LOAD-FAIL" % (nick, item))
                continue
            fp.SetPosition(pcbnew.VECTOR2I(0, 0))
            worst, wrot, wpair, wlay = 0.0, None, None, None
            for rot in (0, 90, 180, 270):
                fp.SetOrientationDegrees(rot)
                for lname, lay in (("F.Cu", pcbnew.F_Cu), ("B.Cu", pcbnew.B_Cu)):
                    w, pair = max_intra_overlap_mm2(fp, lay)
                    if w > worst:
                        worst, wrot, wpair, wlay = w, rot, pair, lname
            if worst > TOL_MM2:
                flagged.append((nick, item, worst, wrot, wlay,
                                describe_pair(wpair[0]), describe_pair(wpair[1])))
            print("  %-11s %-52s worst=%.6f mm^2 @rot%-4s %-5s %s"
                  % (nick, item, worst, wrot, wlay or "-",
                     "OK" if worst <= TOL_MM2 else "*** OVERLAP ***"))
    if flagged:
        print("\n  -- B2 detail --")
        for nick, item, w, rot, lay, a, b in flagged:
            print("  %s:%s  %.6f mm^2 @rot%s on %s" % (nick, item, w, rot, lay))
            print("      A = %s" % a)
            print("      B = %s" % b)

    print("\n  -- B3. 全部本地库封装：焊盘相对角分布（静态签名） --")
    for nick, libdir in sorted(libs.items()):
        for fn in sorted(os.listdir(libdir)):
            if not fn.endswith(".kicad_mod"):
                continue
            item = fn[:-len(".kicad_mod")]
            fp = pcbnew.FootprintLoad(libdir, item)
            if fp is None:
                continue
            hist = collections.Counter(round(p.GetOrientationDegrees() % 360.0, 3)
                                       for p in fp.Pads())
            n = sum(hist.values())
            print("  %-11s %-52s n=%-3d angles=%s"
                  % (nick, item, n, dict(sorted(hist.items()))))

    print("\n== 完成 ==")
    return 0


if __name__ == "__main__":
    sys.exit(main())
