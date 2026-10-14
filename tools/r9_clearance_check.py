"""R9 几何净距实测。

用法: python3 tools/r9_clearance_check.py
只做测量，不改动任何文件。所有数值由 pcbnew 读板子直接算出。

核心函数 rect_vs_capsule() 先用已知案例校验：
  矩形 x[24.275,25.925] y[1.50,23.00]  vs  /+12V 对角线 (23.75,21.25)->(21.75,23.25) w=0.80
  应得几何距离 0.525 mm，减半宽 0.40 => 净距 +0.125 mm
"""
import math

from kicad_runtime import ensure_pcbnew

ensure_pcbnew()
import pcbnew

M = 1e6
BOARD = "PCIe_to_M2.kicad_pcb"
SELF_NET = "/+3V3"

F_CU = 0
B_CU = 2
IN1_CU = 4
IN2_CU = 6

H6 = (26.85, 24.00, 0.55)   # np_thru_hole drill 1.10
H7 = (26.85, 4.00, 0.80)    # np_thru_hole drill 1.60


def _seg_pt_dist(px, py, ax, ay, bx, by):
    """点 (px,py) 到线段 ab 的最短距离，返回 (距离, 线段上的落点, t)"""
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 < 1e-18:
        return math.hypot(px - ax, py - ay), (ax, ay), 0.0
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    qx, qy = ax + t * dx, ay + t * dy
    return math.hypot(px - qx, py - qy), (qx, qy), t


def _pt_rect_dist(px, py, x0, y0, x1, y1):
    dx = max(x0 - px, 0.0, px - x1)
    dy = max(y0 - py, 0.0, py - y1)
    return math.hypot(dx, dy)


def _seg_seg(a, b, c, d):
    """两线段是否相交"""
    def cr(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    d1, d2 = cr(c, d, a), cr(c, d, b)
    d3, d4 = cr(a, b, c), cr(a, b, d)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
        return True
    return False


def rect_vs_capsule(x0, y0, x1, y1, w_box, ax, ay, bx, by, w_seg):
    """轴对齐矩形(含半宽 w_box) 与 胶囊形走线(中心线 ab + 半宽) 的净距。

    < 0 表示铜重叠。已用已知案例校验。
    """
    hw = w_seg / 2.0
    hb = w_box / 2.0
    bx0, by0, bx1, by1 = x0 - hb, y0 - hb, x1 + hb, y1 + hb

    # 1) 胶囊中心线端点是否落在盒内
    if (bx0 <= ax <= bx1 and by0 <= ay <= by1) or (bx0 <= bx <= bx1 and by0 <= by <= by1):
        return -hw
    # 2) 盒的四条边与中心线是否相交
    if (min(ax, bx) <= bx1 and max(ax, bx) >= bx0
            and min(ay, by) <= by1 and max(ay, by) >= by0
            and (_seg_seg((bx0, by0), (bx1, by0), (ax, ay), (bx, by))
                 or _seg_seg((bx1, by0), (bx1, by1), (ax, ay), (bx, by))
                 or _seg_seg((bx1, by1), (bx0, by1), (ax, ay), (bx, by))
                 or _seg_seg((bx0, by1), (bx0, by0), (ax, ay), (bx, by)))):
        return -hw
    # 3) 盒的 4 个角到中心线的距离
    best = min(_seg_pt_dist(cx, cy, ax, ay, bx, by)[0]
               for cx, cy in ((bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)))
    # 4) 中心线 2 个端点到盒的距离
    best = min(best,
               _pt_rect_dist(ax, ay, bx0, by0, bx1, by1),
               _pt_rect_dist(bx, by, bx0, by0, bx1, by1))
    return best - hw


def capsule_to_pt(ax, ay, bx, by, px, py):
    """点 (px,py) 到走线中心线 ab 的最短距离（不含半宽）"""
    return _seg_pt_dist(px, py, ax, ay, bx, by)[0]


def rect_vs_hole(x0, y0, x1, y1, cx, cy, r):
    """盒到圆孔的净距(< 0 表示盒与孔重叠)"""
    return _pt_rect_dist(cx, cy, x0, y0, x1, y1) - r


def selftest():
    d = rect_vs_capsule(25.10, 1.50, 25.10, 23.00, 1.65,
                        23.75, 21.25, 21.75, 23.25, 0.80)
    ok = abs(d - 0.125) < 1e-9
    print("[selftest] 已知案例 /+12V 对角线 vs 主干 => %+.3f mm  (期望 +0.125)  %s"
          % (d, "OK" if ok else "FAIL"))
    return ok


def main():
    b = pcbnew.LoadBoard(BOARD)
    ni = b.GetNetInfo()
    NB = ni.NetsByName()
    nets = {int(v.GetNetCode()): str(k) for k, v in NB.items()}
    nn = lambda c: nets.get(int(c), "?")
    MY_CODE = int(next(v.GetNetCode() for k, v in NB.items()
                       if str(k) == SELF_NET))
    assert MY_CODE > 0, "net %s not found" % SELF_NET

    dr = b.GetDesignSettings()
    print("\n板子设计规则: min_clearance=%.3f  hole_clearance=%.3f  hole_to_hole=%.3f  "
          "silk_clearance=%.3f"
          % (dr.m_MinClearance / M, dr.m_HoleClearance / M,
             dr.m_HoleToHoleMin / M, dr.m_SilkClearance / M))

    print("\n=== 1) 既有设计里 H6/H7 孔最近的铜 (基线参照) ===")
    for ref, h in (("H6", H6), ("H7", H7)):
        best = None
        for tr in b.GetTracks():
            if isinstance(tr, pcbnew.PCB_VIA):
                cx = tr.GetStart().x / M
                cy = tr.GetStart().y / M
                d = math.hypot(cx - h[0], cy - h[1]) - tr.GetWidth() / M / 2 - h[2]
                what = "%s via d=%.2f %s" % (nn(tr.GetNetCode()), tr.GetWidth() / M,
                                             tr.GetLayerName())
            elif isinstance(tr, pcbnew.PCB_TRACK):
                d = capsule_to_pt(tr.GetStart().x / M, tr.GetStart().y / M,
                                  tr.GetEnd().x / M, tr.GetEnd().y / M,
                                  h[0], h[1]) - tr.GetWidth() / M / 2 - h[2]
                what = "%s %s w=%.2f" % (nn(tr.GetNetCode()), tr.GetLayerName(),
                                         tr.GetWidth() / M)
            else:
                continue
            if best is None or d < best[0]:
                best = (d, what)
        print("  %s @ (%.2f, %.2f) drill r=%.2f  => 最近铜 %+6.3f mm   %s"
              % (ref, h[0], h[1], h[2], best[0], best[1]))

    print("\n=== 2) 主干 (x_c=25.10) 宽度 x 顶端 y 扫描  (落地值 w=1.60, y=22.950) ===")
    print("      约束: H7 要求 x_c+w/2<=26.05-x ; +12V 对角线要求 x_c-w/2>=24.15+x")
    print("            x_c=25.10 恰为 24.15 与 26.05 的中点, 两侧余量恒等 = 0.95 - w/2")
    for w in (1.70, 1.65, 1.60, 1.55, 1.50):
        for Y in (23.00, 22.95, 22.85, 22.70):
            d12 = rect_vs_capsule(25.10 - w / 2, 1.50, 25.10 + w / 2, Y, 0.0,
                                  23.75, 21.25, 21.75, 23.25, 0.80)
            d7 = rect_vs_hole(25.10 - w / 2, 1.50, 25.10 + w / 2, Y, *H7)
            d6 = rect_vs_hole(25.10 - w / 2, 1.50, 25.10 + w / 2, Y, *H6)
            print("      w=%.2f  top y=%.2f : +12V 对角线 %+6.3f | H7 %+6.3f | H6 %+6.3f"
                  % (w, Y, d12, d7, d6))

    print("\n=== 3) F.Cu 顶端短接 (x 25.10 -> 31.50, w=0.60) 不同 y 的余量 ===")
    print("      落地值 y=22.950 ;  y=22.861 是 /PET3_P 0.1270mm 局部覆盖的硬下界")
    for y in (23.00, 22.95, 22.861, 22.85, 22.70, 22.55, 22.40, 22.15):
        y0, y1 = y - 0.30, y + 0.30
        d6 = rect_vs_hole(25.10, y0, 31.50, y1, *H6)
        d7 = rect_vs_hole(25.10, y0, 31.50, y1, *H7)
        rows = []
        for tr in b.GetTracks():
            if not isinstance(tr, pcbnew.PCB_TRACK) or tr.GetLayer() != F_CU:
                continue
            if tr.GetNetCode() == MY_CODE:
                continue
            d = rect_vs_capsule(25.10, y0, 31.50, y1, 0.0,
                                tr.GetStart().x / M, tr.GetStart().y / M,
                                tr.GetEnd().x / M, tr.GetEnd().y / M,
                                tr.GetWidth() / M)
            rows.append((d, nn(tr.GetNetCode()), tr.GetWidth() / M,
                         tr.GetStart().x / M, tr.GetStart().y / M,
                         tr.GetEnd().x / M, tr.GetEnd().y / M))
        rows.sort()
        r = rows[0]
        print("      y=%.2f : H6 %+6.3f | H7 %+6.3f | 最差跨网络 %+6.3f  %-9s w=%.2f (%.2f,%.2f)->(%.2f,%.2f)"
              % (y, d6, d7, r[0], r[1], r[2], r[3], r[4], r[5], r[6]))

    print("\n=== 4) 孔净距与电学下限 (w>=1.60) 是否可兼得 ===")
    print("      x_c 固定 = 25.10 (24.15 与 26.05 的中点, 使两侧余量恒等)")
    print("      约束: 25.10 - w/2 >= 24.15  (In1.Cu /+12V 对角线右铜边)")
    print("            25.10 + w/2 <= 26.05 - 孔净距  (H7 孔边)")
    print("            => w <= 2*(25.10-24.15) - 2*孔净距 = 1.90 - 2*孔净距")
    X_C = 25.10
    for hole_margin in (0.100, 0.125, 0.150, 0.200, 0.300):
        wmax = 2 * (X_C - 24.15) - 2 * hole_margin
        print("      孔净距 %.3f mm : w <= %.3f mm  %s"
              % (hole_margin, wmax, "(>=1.60 达标)" if wmax >= 1.60 else "(<1.60 电学不达标)"))
    print("      -> w=1.70 两侧净距正好 0.100mm, 等于全局 min_clearance, 零余量")
    print("         (会被一次设计规则收紧直接打成违规); 取 w=1.60 留 0.050mm 余量")

    print("\n=== 5) via B vs /PET3_P (B.Cu, 局部间距覆盖 0.1270 mm) ===")
    print("      /PET3_P 是 PCIe TX 差分对, 带 0.1270mm 局部间距覆盖,")
    print("      覆盖全局 min_clearance=0.100mm。这是顶端 y 的硬下界来源。")
    pet = None
    for tr in b.GetTracks():
        if isinstance(tr, pcbnew.PCB_VIA):
            continue
        if not isinstance(tr, pcbnew.PCB_TRACK):
            continue
        if tr.GetLayer() == B_CU and nn(tr.GetNetCode()) == "/PET3_P" \
                and abs(tr.GetStart().y - tr.GetEnd().y) < 1000:
            pet = tr
            break
    if pet is None:
        print("      (未在板上找到水平 /PET3_P, 跳过)")
    else:
        ty = pet.GetStart().y / M
        tw = pet.GetWidth() / M
        xa = min(pet.GetStart().x, pet.GetEnd().x) / M
        xb = max(pet.GetStart().x, pet.GetEnd().x) / M
        print("      板上实测 /PET3_P on B.Cu : y=%.4f  w=%.3f  x[%.4f,%.4f]"
              "  铜上边 y=%.4f" % (ty, tw, xa, xb, ty + tw / 2))
        print("      via B pad size=0.600 (pad 下边 = y - 0.300), drill=0.300")
        VIA_SIZE = 0.600    # 与板上写入的 (size 0.6) 一致
        print("      %-10s %-12s %-14s %s" % ("via y", "铜-焊盘实际", "vs 需 0.1270",
                                              "vs 需 0.1000"))
        for yv in (22.950, 22.861, 22.850, 22.800, 22.700):
            pad0 = yv - VIA_SIZE / 2.0
            gap = pad0 - (ty + tw / 2.0)
            d127 = gap - 0.127
            print("      %-10.3f %+11.4f   %s   %s"
                  % (yv, gap,
                     "PASS (+%0.4f)" % d127 if d127 >= 0 else "FAIL (%+0.4f)" % d127,
                     "PASS" if gap >= 0.100 else "FAIL"))
        yneed = (ty + tw / 2.0) + VIA_SIZE / 2.0 + 0.127
        print("      -> via B 的 y 必须 >= %.4f 才满足 0.1270mm 局部覆盖" % yneed)
        g = (22.950 - VIA_SIZE / 2.0) - (ty + tw / 2.0)
        print("      -> 落地取 y=22.950 : 实际 %.4f mm, 超局部覆盖 %.4f mm"
              "  (%s)" % (g, g - 0.127,
                          "达标" if g >= 0.127 else "不达标"))
        print("      -> 反证: 早前 y=22.850 只有 %.4f mm, DRC 实测报 0.1163 mm -> 违规"
              % ((22.850 - VIA_SIZE / 2.0) - (ty + tw / 2.0)))


if __name__ == "__main__":
    assert selftest(), "selftest failed"
    main()
