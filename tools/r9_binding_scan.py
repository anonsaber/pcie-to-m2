#!/usr/bin/env python3
"""
R9-① 约束源扫描 —— 把"主干到底能做多宽"拆到具体障碍条目。

目的：回答一个具体问题——在本板上，从 y≈1.5 直上到 y≈23.0 的竖直 In1.Cu
第二馈入主干，2.0 mm 线宽是否存在任何可行位置；如果不存在，物理上限是多少，
以及是哪个障碍在卡。

障碍分三类，全部从 .kicad_pcb 文本层实测：
  A. H6 / H7 定位孔 —— 它们是 J2 封装内的 `(pad ... np_thru_hole ...)`，
     drill == size（零铜环），**不是** `(via ...)`，所以任何只统计
     `(via ...)` 条目的扫描都看不见它们。DRC 的 hole_clearance 检查
     会把"铜圈覆盖孔圆"判为 error（本板该规则下限 = 0 mm，即允许相切、
     不允许重叠）。
  B. 同层异网络铜 —— DRC 只在同一铜层内查 clearance，所以主干只看 In1.Cu。
  C. 满高 via 的 pad 圆 —— 本板 93 个 via 全部是 `(layers "F.Cu" "B.Cu")`
     满高，故每层都触及。

用法：
    export PCIE_M2_KICAD_PYTHON=1
    export PCIE_M2_KICAD_CLI=/usr/bin/kicad-cli
    python3 tools/r9_binding_scan.py
"""
from __future__ import annotations

import math
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(REPO, "PCIe_to_M2.kicad_pcb")

SEG_RE = re.compile(
    r"\(segment\s*\(start\s+(-?[\d.]+)\s+(-?[\d.]+)\)\s*\(end\s+(-?[\d.]+)\s+(-?[\d.]+)\)"
    r"\s*\(width\s+([\d.]+)\)\s*\(layer\s+\"([^\"]+)\"\)\s*\(net\s+\"([^\"]+)\"\)"
)
VIA_RE = re.compile(
    r"\(via\s*\(at\s+(-?[\d.]+)\s+(-?[\d.]+)\)\s*\(size\s+([\d.]+)\)\s*\(drill\s+([\d.]+)\)"
    r"\s*\(layers\s+\"([^\"]+)\"\s+\"([^\"]+)\"\)\s*\(net\s+\"([^\"]+)\"\)"
)

NET_WANT = "/+3V3"
TRUNK_LAYER = "In1.Cu"
MIN_CLR = 0.100          # JLC 内层最小间距 / 本板 min_clearance
H6 = (26.85, 24.00, 0.55)   # J2 定位孔, drill 1.10
H7 = (26.85, 4.00, 0.80)    # J2 定位孔, drill 1.60

# 候选主干顶端 y：24.00 是 lead 原版；23.00 是"落在既有 F.Cu 主干顶端"的取法
CANDIDATES = [
    # (label, x_c, w, y1, top_via_y)
    ("lead 原版", 26.20, 2.00, 24.00, 24.00),
    ("w=1.60 @25.10, 顶 23.00", 25.10, 1.60, 23.00, 23.00),
    ("w=1.65 @25.10, 顶 23.00", 25.10, 1.65, 23.00, 23.00),
    ("w=1.20 @25.10, 顶 23.00", 25.10, 1.20, 23.00, 23.00),
    ("w=2.00 @25.05, 顶 20.70", 25.05, 2.00, 20.70, 20.70),
]

VIA_R, VIA_DRILL_R, H6_R = 0.30, 0.15, H6[2]
HOLE_TO_HOLE_MIN = 0.25   # 本板设计规则


def load():
    with open(PCB, encoding="utf-8") as fh:
        txt = fh.read()
    segs = [dict(x1=float(a), y1=float(b), x2=float(c), y2=float(d),
                 w=float(e), layer=l, net=n)
            for a, b, c, d, e, l, n in SEG_RE.findall(txt)]
    vias = [dict(x=float(a), y=float(b), r=float(c) / 2, drill_r=float(dr) / 2,
                 layers=(l1, l2), net=n)
            for a, b, c, dr, l1, l2, n in VIA_RE.findall(txt)]
    return segs, vias


def _proj(ax, ay, bx, by, px, py):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return ax + t * dx, ay + t * dy


def point_rect(px, py, x0, y0, x1, y1):
    dx = max(x0 - px, 0.0, px - x1)
    dy = max(y0 - py, 0.0, py - y1)
    return math.hypot(dx, dy)


def capsule_rect(seg, x0, y0, x1, y1):
    """胶囊(走线) vs 矩形(主干铜区) 的有符号净距；<0 = 铜重叠。"""
    ax, ay, bx, by = seg["x1"], seg["y1"], seg["x2"], seg["y2"]
    hw = seg["w"] / 2
    if (x0 <= ax <= x1 and y0 <= ay <= y1) or (x0 <= bx <= x1 and y0 <= by <= y1):
        return -hw
    best = min(point_rect(ax, ay, x0, y0, x1, y1), point_rect(bx, by, x0, y0, x1, y1))
    for cx, cy in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        qx, qy = _proj(ax, ay, bx, by, cx, cy)
        best = min(best, math.hypot(cx - qx, cy - qy))
    return best - hw


def hole_rect(cx, cy, r, x0, y0, x1, y1):
    px = max(x0, min(cx, x1))
    py = max(y0, min(cy, y1))
    return math.hypot(cx - px, cy - py) - r


def rect_rect(a, b):
    dx = max(a[0] - b[2], 0.0, b[0] - a[2])
    dy = max(a[1] - b[3], 0.0, b[1] - a[3])
    return math.hypot(dx, dy)


def seg_tag(s):
    return (f'{s["net"]} w={s["w"]} '
            f'({min(s["x1"], s["x2"]):.2f},{min(s["y1"], s["y2"]):.2f})->'
            f'({max(s["x1"], s["x2"]):.2f},{max(s["y1"], s["y2"]):.2f})')


def analyse(segs, vias, xc, w, y0, y1):
    """返回 [(净距, 障碍描述)]，按净距升序。"""
    x0, x1 = xc - w / 2, xc + w / 2
    out = [(hole_rect(H7[0], H7[1], H7[2], x0, y0, x1, y1),
            f"H7 定位孔 ({H7[0]:.2f},{H7[1]:.2f}) drill {2*H7[2]:.2f}  [NPTH pad, 非 via]"),
           (hole_rect(H6[0], H6[1], H6[2], x0, y0, x1, y1),
            f"H6 定位孔 ({H6[0]:.2f},{H6[1]:.2f}) drill {2*H6[2]:.2f}  [NPTH pad, 非 via]")]
    for s in segs:
        if s["layer"] != TRUNK_LAYER or s["net"] == NET_WANT:
            continue
        out.append((capsule_rect(s, x0, y0, x1, y1), f"同层 {seg_tag(s)}"))
    for v in vias:
        if v["layers"] != ("F.Cu", "B.Cu"):
            continue
        d = point_rect(v["x"], v["y"], x0, y0, x1, y1) - v["r"]
        if v["net"] != NET_WANT:
            out.append((d, f"满高 via {v['net']} @({v['x']:.2f},{v['y']:.2f}) r={v['r']:.2f}"))
    out.sort(key=lambda r: r[0])
    return out, (x0, y0, x1, y1)


def main() -> int:
    segs, vias = load()
    print("=" * 92)
    print("R9-① 约束源扫描  (%s)" % os.path.basename(PCB))
    print("=" * 92)
    print(f"parsed {len(segs)} segments / {len(vias)} vias from file text")
    print(f"trunk layer = {TRUNK_LAYER} (DRC 只查同层)   min_clearance = {MIN_CLR}")
    print(f"孔障碍: H6 ({H6[0]},{H6[1]}) r={H6[2]} | H7 ({H7[0]},{H7[1]}) r={H7[2]}")
    print("        二者均为 J2 封装内的 np_thru_hole pad, drill == size（零铜环）\n")

    # --- (1) 逐 x_c 找最大可行线宽，并标出卡住的障碍 -------------------------
    print("(1) 逐 x_c 求最大可行线宽（主干 y[1.50, 23.00]，全部障碍净距 >= 0.10mm）")
    print(f"{'x_c':>6} | {'w_max':>5} | {'H6 孔距':>8} {'H7 孔距':>8} | 约束源")
    best_w = 0.0
    best_at = None
    for i in range(int((34.0 - 18.0) / 0.05) + 1):
        xc = round(18.0 + 0.05 * i, 2)
        wm = 0.0
        for j in range(int(40)):            # 0.20 .. 2.00 step 0.05
            w = round(0.20 + 0.05 * j, 2)
            obs, _ = analyse(segs, vias, xc, w, 1.50, 23.00)
            if obs[0][0] >= MIN_CLR:
                wm = w
        if wm > best_w or (wm == best_w and best_at is None):
            best_w, best_at = wm, xc
        if 24.40 <= xc <= 26.50 or 32.60 <= xc <= 34.00:
            obs, _ = analyse(segs, vias, xc, wm or 0.20, 1.50, 23.00)
            h6 = hole_rect(H6[0], H6[1], H6[2], xc - (wm or .2) / 2, 1.5,
                           xc + (wm or .2) / 2, 23.0)
            h7 = hole_rect(H7[0], H7[1], H7[2], xc - (wm or .2) / 2, 1.5,
                           xc + (wm or .2) / 2, 23.0)
            print(f"{xc:6.2f} | {wm:5.2f} | {h6:+8.3f} {h7:+8.3f} | {obs[0][1]}")
    print(f"\n  => 全板 x 范围内 2.0 mm 可行位置: "
          f"{'无' if best_w < 2.0 else '有（见上）'}")
    print(f"     x[24.40,26.50] 走廊内最大可行线宽 = {best_w:.2f} mm (x_c={best_at:.2f})")

    # --- (2) 候选几何逐条障碍表 ---------------------------------------------
    print("\n" + "-" * 92)
    print("(2) 候选几何的完整障碍表")
    print("-" * 92)
    for label, xc, w, y1, vty in CANDIDATES:
        obs, bb = analyse(segs, vias, xc, w, 1.50, y1)
        hg = abs(xc - H6[0]) - VIA_DRILL_R - H6_R
        pc = abs(xc - H6[0]) - VIA_R - H6_R
        errs = [o for o in obs if o[0] < 0.0]
        tight = [o for o in obs if 0.0 <= o[0] < MIN_CLR]
        print(f"\n{label}   主干铜区 x[{bb[0]:.2f},{bb[2]:.2f}] y[1.50,{y1:.2f}] "
              f"长度 {y1-1.50:.2f} mm")
        print(f"  顶端 via @({xc:.2f},{vty:.2f})  vs H6 :  孔-孔 {hg:+.3f} mm "
              f"(下限 {HOLE_TO_HOLE_MIN})  |  pad-pad {pc:+.3f} mm")
        print(f"  DRC error 候选 (净距 < 0) : {len(errs)}")
        for d, t in errs:
            print(f"      {d:+.3f} mm  {t}")
        print(f"  紧界 (0 <= 净距 < {MIN_CLR}) : {len(tight)}")
        for d, t in tight:
            print(f"      {d:+.3f} mm  {t}")
        print(f"  最紧 5 条：")
        for d, t in obs[:5]:
            mark = "ERR" if d < 0 else ("TIGHT" if d < MIN_CLR else "ok")
            print(f"      {d:+.3f} mm  [{mark:5s}] {t}")

    # --- (3) F.Cu 顶端短接的可行性 ------------------------------------------
    print("\n" + "-" * 92)
    print("(3) F.Cu 顶端短接：从 (x_c, y_top) 水平走到既有主干 (31.50, y) 的净空")
    print("-" * 92)
    for ytop, wtop in ((24.00, 0.60), (23.00, 0.60), (23.15, 0.60), (23.50, 0.60)):
        print(f"\n  F.Cu 水平 y={ytop:.2f} w={wtop}  铜带 y[{ytop-wtop/2:.2f},"
              f"{ytop+wtop/2:.2f}]   自 x_c 到 x=31.50")
        for xc in (26.20, 25.10):
            row = []
            for s in segs:
                if s["layer"] != "F.Cu" or s["net"] == NET_WANT:
                    continue
                d = capsule_rect(s, xc, ytop - wtop / 2, 31.50, ytop + wtop / 2)
                row.append((d, seg_tag(s)))
            row.sort(key=lambda r: r[0])
            h6 = hole_rect(H6[0], H6[1], H6[2], xc, ytop - wtop / 2, 31.50, ytop + wtop / 2)
            h7 = hole_rect(H7[0], H7[1], H7[2], xc, ytop - wtop / 2, 31.50, ytop + wtop / 2)
            print(f"    x_c={xc:.2f}:  最差同层 {row[0][0]:+.3f} mm  {row[0][1]}")
            print(f"                 H6 孔距 {h6:+.3f} | H7 孔距 {h7:+.3f}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
