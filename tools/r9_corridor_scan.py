#!/usr/bin/env python3
"""
R9-① 走廊扫描器 —— 给"第二路电源馈入"找一条物理上真的走得通的走廊。

背景：把 x=26.2 / w=2.0 的 In1.Cu 主干 + y=24.0 的 F.Cu 短接落到板上跑 DRC，
得到 8 条 error，全部指向两个 J2 定位孔：
  * H7  NPTH  (26.85, 4.00)   drill 1.60
  * H6  NPTH  (26.85, 24.00)  drill 1.10
本板 `hole_to_hole` 最小 0.2500 mm，`hole_clearance` 最小 0 mm。

本脚本：
  1. 从 .kicad_pcb 文本层解析 4 层铜上的全部走线 / 过孔 / 定位孔，建只读障碍表。
  2. 对每个候选主干中心 x，量出 w=2.0 的矩形主干 (y 1.5..24.0) 对 H6/H7 的
     `hole_clearance`，以及对所有异网络铜的最小净距。
  3. 再对"主干顶端放 via"的位置量出 via<->H6 的 `hole_to_hole` 间距。

纯分析，不改板子。

用法：
    export PCIE_M2_KICAD_PYTHON=1
    export PCIE_M2_KICAD_CLI=/usr/bin/kicad-cli
    python3 tools/r9_corridor_scan.py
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
TRUNK_LAYER = "In1.Cu"      # DRC checks clearance only within one copper layer
TRUNK_W = 2.0
TRUNK_Y0, TRUNK_Y1 = 1.5, 24.0
VIA_R, VIA_DRILL_R = 0.30, 0.15
H6 = (26.85, 24.00, 0.55)     # J2 locating hole, drill 1.10
H7 = (26.85, 4.00, 0.80)      # J2 locating hole, drill 1.60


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
    """Signed clearance, capsule(seg) vs rect. <0 means copper overlap."""
    ax, ay, bx, by = seg["x1"], seg["y1"], seg["x2"], seg["y2"]
    hw = seg["w"] / 2
    if (x0 <= ax <= x1 and y0 <= ay <= y1) or (x0 <= bx <= x1 and y0 <= by <= y1):
        return -hw
    best = min(point_rect(ax, ay, x0, y0, x1, y1), point_rect(bx, by, x0, y0, x1, y1))
    for cx, cy in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        qx, qy = _proj(ax, ay, bx, by, cx, cy)
        best = min(best, math.hypot(cx - qx, cy - qy))
    return best - hw


def hole_clar(cx, cy, r, x0, y0, x1, y1):
    """Signed clearance between a hole circle and a rect (DRC hole_clearance)."""
    px = max(x0, min(cx, x1))
    py = max(y0, min(cy, y1))
    return math.hypot(cx - px, cy - py) - r


def main() -> int:
    segs, vias = load()
    print(f"parsed {len(segs)} segments, {len(vias)} vias")
    print(f"trunk layer under test : {TRUNK_LAYER}   "
          f"(DRC clearance is per-copper-layer, so other layers are not obstacles)")
    print(f"hole obstacles: H7 NPTH {H7[0]},{H7[1]} drill_r={H7[2]}  |  "
          f"H6 NPTH {H6[0]},{H6[1]} drill_r={H6[2]}")

    same = [s for s in segs if s["layer"] == TRUNK_LAYER]
    print(f"\n{TRUNK_LAYER} segments inside x[18,34] y[1.5,24] (same-layer obstacles):")
    for s in same:
        x0, x1 = min(s["x1"], s["x2"]), max(s["x1"], s["x2"])
        y0, y1 = min(s["y1"], s["y2"]), max(s["y1"], s["y2"])
        if x1 < 17 or x0 > 34 or y1 < TRUNK_Y0 or y0 > TRUNK_Y1:
            continue
        print(f"  x[{x0:6.2f},{x1:6.2f}] y[{y0:6.2f},{y1:6.2f}] w={s['w']:5.2f} {s['net']}")

    print(f"\nscanning trunk centre x in [18.0, 33.0] step 0.05, "
          f"w={TRUNK_W}, y {TRUNK_Y0}..{TRUNK_Y1}")
    rows = []
    for i in range(int((33.0 - 18.0) / 0.05) + 1):
        xc = round(18.0 + 0.05 * i, 2)
        x0, x1 = xc - TRUNK_W / 2, xc + TRUNK_W / 2
        h7 = hole_clar(H7[0], H7[1], H7[2], x0, TRUNK_Y0, x1, TRUNK_Y1)
        h6 = hole_clar(H6[0], H6[1], H6[2], x0, TRUNK_Y0, x1, TRUNK_Y1)
        worst = None
        for s in same:
            if s["net"] == NET_WANT:
                continue
            d = capsule_rect(s, x0, TRUNK_Y0, x1, TRUNK_Y1)
            if worst is None or d < worst[0]:
                worst = (d, f'{s["net"]} w={s["w"]} '
                            f'x[{min(s["x1"],s["x2"]):.2f},{max(s["x1"],s["x2"]):.2f}] '
                            f'y[{min(s["y1"],s["y2"]):.2f},{max(s["y1"],s["y2"]):.2f}]')
        # same-layer via pads
        for v in vias:
            if v["layers"] == ("F.Cu", "B.Cu"):   # full-height vias touch In1.Cu
                d = point_rect(v["x"], v["y"], x0, TRUNK_Y0, x1, TRUNK_Y1) - v["r"]
                if v["net"] != NET_WANT and (worst is None or d < worst[0]):
                    worst = (d, f'via {v["net"]} @({v["x"]},{v["y"]}) r={v["r"]}')
        rows.append((xc, h7, h6, worst))

    ok = [r for r in rows if r[1] >= 0 and r[2] >= 0 and r[3][0] >= 0.1]
    print(f"\n--- FEASIBLE trunk x_c (clears H6, H7, and every same-layer "
          f"cross-net copper by >= 0.10mm): {len(ok)} of {len(rows)}")
    if ok:
        print(f"    x_c window: {ok[0][0]:.2f} .. {ok[-1][0]:.2f}")
        print(f"\n{'x_c':>6} | {'H7 clr':>7} {'H6 clr':>7} | {'worst clr':>8}  offender")
        for xc, h7, h6, worst in ok:
            print(f"{xc:6.2f} | {h7:+7.3f} {h6:+7.3f} | {worst[0]:+7.3f}  "
                  f"{worst[1]}")

    print("\n--- via at the trunk top (x_c, 24.0) vs H6  [hole_to_hole min 0.25]")
    print(f"{'x_c':>6} | {'hole gap':>9} {'pad clr':>9}  verdict")
    for xc, h7, h6, worst in (ok or rows):
        d = abs(xc - H6[0])
        hg = d - VIA_DRILL_R - H6[2]
        pc = d - VIA_R - H6[2]
        v = "OK" if hg >= 0.25 else ("touching" if hg >= 0 else "HOLE OVERLAP")
        print(f"{xc:6.2f} | {hg:+9.3f} {pc:+9.3f}  {v}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
