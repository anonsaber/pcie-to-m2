#!/usr/bin/env python3
"""J2 端固定焊盘逐层几何量线（footprint 本地坐标系）。

用途：对 J2（UMAX 91302-42-067RDM, JLC C601195）端固定焊盘在本工程封装里
的 F.Cu / F.Mask / F.Paste 三层实际几何做量线，判定每层的矩形方向与尺寸。

坐标系（footprint 本地，单位 mm）：
    X = 长轴 = 触点步进方向（pad1 -> pad75）
    Y = 宽轴 = 两排触点排列方向
端固定焊盘中心期望在 (±10.3500, -3.0000)。
UMAX 原厂 sheet2 推荐：端固定焊盘 = 1.20（沿长轴 X）x 2.75（沿宽轴 Y）。

用法：
    python3 measure_footprint_end_pad_layers.py [board.kicad_pcb]

输出版本化记录见 measure_footprint_end_pad_layers_output.txt。
"""
import math
import sys
from itertools import combinations

import pcbnew

NM = 1e6
DEF_BOARD = "/home/okabe/Repo/pcie-to-m2/PCIe_to_M2.kicad_pcb"
PAD_GROUPS = ["1", "3", "73", "75"]


def mm(v):
    return v / NM


def to_local(fp, x, y):
    """BOARD 坐标 -> footprint 本地坐标（KiCad 旋转约定，y 向下）。

    正变换：board = pos + R(theta) * local，其中
        x' = x*cos + y*sin ,  y' = -x*sin + y*cos
    已用 pad1/pad75 的 GetFPRelativePosition() 自检。
    """
    dx = mm(x) - mm(fp.GetPosition().x)
    dy = mm(y) - mm(fp.GetPosition().y)
    th = math.radians(fp.GetOrientationDegrees())
    c, s = math.cos(th), math.sin(th)
    return dx * c - dy * s, dx * s + dy * c


def poly_points_local(fp, poly):
    pts = []
    for i in range(poly.OutlineCount()):
        outline = poly.Outline(i)
        for j in range(outline.PointCount()):
            p = outline.CPoint(j)
            pts.append(to_local(fp, p.x, p.y))
    return pts


def axis_aligned_rects(pts, eps=1e-3):
    """返回顶点集合里能构成的轴对齐矩形 (w, h, cx, cy)。

    取法：任取两 X、两 Y，若四角都在顶点集合中，则视为一个矩形候选。
    端固定焊盘矩形与触点矩形都是这种矩形，按面积排序输出。
    """
    xs = sorted({round(p[0], 4) for p in pts})
    ys = sorted({round(p[1], 4) for p in pts})
    have = {(round(p[0], 4), round(p[1], 4)) for p in pts}
    rects = []
    for x0, x1 in combinations(xs, 2):
        for y0, y1 in combinations(ys, 2):
            corners = [(x0, y0), (x0, y1), (x1, y0), (x1, y1)]
            if all(c in have for c in corners):
                w, h = x1 - x0, y1 - y0
                if w > eps and h > eps:
                    rects.append((w, h, (x0 + x1) / 2, (y0 + y1) / 2))
    # 去掉被更大矩形包含的候选（同中心、严格更小）
    out = []
    for r in sorted(rects, key=lambda t: -(t[0] * t[1])):
        if not any(abs(r[0] - s[0]) < eps and abs(r[1] - s[1]) < eps
                   and abs(r[2] - s[2]) < eps and abs(r[3] - s[3]) < eps
                   for s in out):
            out.append(r)
    return out


def main(path):
    board = pcbnew.LoadBoard(path)
    fp = None
    for f in board.GetFootprints():
        if f.GetReference() == "J2":
            fp = f
            break
    if fp is None:
        raise SystemExit("J2 not found")

    print("board     :", path)
    print("footprint :", fp.GetFPID().GetLibItemName())
    print("at        : (%.4f, %.4f) rot %.1f"
          % (mm(fp.GetPosition().x), mm(fp.GetPosition().y), fp.GetOrientationDegrees()))
    print("坐标系    : 本地 X = 长轴(触点步进) / 本地 Y = 宽轴(两排排列)")
    print()

    print("--- 自检 to_local() vs GetFPRelativePosition() ---")
    for pad in fp.Pads():
        if pad.GetNumber() not in PAD_GROUPS:
            continue
        ref = pad.GetFPRelativePosition()
        calc = to_local(fp, pad.GetPosition().x, pad.GetPosition().y)
        print("  pad %-3s ref=(%.4f,%.4f) calc=(%.4f,%.4f) ok=%s"
              % (pad.GetNumber(), mm(ref.x), mm(ref.y), calc[0], calc[1],
                 abs(mm(ref.x) - calc[0]) < 1e-3 and abs(mm(ref.y) - calc[1]) < 1e-3))
    print()

    print("=== 逐层：端固定焊盘矩形 + 多边形包围盒（本地坐标，mm）===")
    print("%-5s %-7s %10s %10s %19s | %10s %10s %19s" %
          ("pad", "layer", "矩形X长轴", "矩形Y宽轴", "矩形中心(x,y)",
           "bboxX", "bboxY", "bbox中心(x,y)"))
    for pad in fp.Pads():
        if pad.GetNumber() not in PAD_GROUPS:
            continue
        for layer, lname in ((pcbnew.F_Cu, "F.Cu"), (pcbnew.F_Mask, "F.Mask")):
            pts = poly_points_local(fp, pad.GetEffectivePolygon(layer))
            if not pts:
                continue
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            bw, bh = max(xs) - min(xs), max(ys) - min(ys)
            bcx, bcy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            rects = axis_aligned_rects(pts)
            if rects:
                w, h, cx, cy = rects[0]
                rtxt = "%10.4f %10.4f   (%8.4f,%8.4f)" % (w, h, cx, cy)
            else:
                rtxt = "%10s %10s   %19s" % ("-", "-", "-")
            print("%-5s %-7s %s | %10.4f %10.4f   (%8.4f,%8.4f)"
                  % (pad.GetNumber(), lname, rtxt, bw, bh, bcx, bcy))
    print()

    print("=== F.Paste：footprint 层图形矩形（已换算到本地坐标）===")
    print("%11s %11s %19s" % ("沿长轴X/mm", "沿宽轴Y/mm", "中心(x,y)/mm"))
    for g in fp.GraphicalItems():
        if g.GetLayer() != pcbnew.F_Paste:
            continue
        ax, ay = to_local(fp, g.GetStart().x, g.GetStart().y)
        bx, by = to_local(fp, g.GetEnd().x, g.GetEnd().y)
        print("%11.4f %11.4f   (%8.4f,%8.4f)"
              % (abs(bx - ax), abs(by - ay), (ax + bx) / 2, (ay + by) / 2))

    print()
    print("=== pad1 / pad75 F.Cu 多边形全部顶点（本地坐标，便于人工核对形状）===")
    for pad in fp.Pads():
        if pad.GetNumber() not in ("1", "75"):
            continue
        pts = poly_points_local(fp, pad.GetEffectivePolygon(pcbnew.F_Cu))
        uniq = sorted({(round(a, 4), round(b, 4)) for a, b in pts})
        print(" pad %-3s (%d 顶点):" % (pad.GetNumber(), len(uniq)))
        for a, b in uniq:
            print("   (%9.4f, %9.4f)" % (a, b))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else DEF_BOARD)
