#!/usr/bin/env python3
"""
R9-① In1.Cu 1.60mm 双馈入第二路电源走线 —— 落地实现脚本。

新增几何（全部为 /+3V3 网络，纯增量，不触碰任何既有铜皮）：

  1. via A        (25.100, 1.500)   size 0.60 / drill 0.30  layers F.Cu-B.Cu
  2. In1.Cu trunk (25.100, 1.500) -> (25.100, 22.950)  w = 1.60
  3. via B        (25.100, 22.950)  size 0.60 / drill 0.30  layers F.Cu-B.Cu
  4. F.Cu horiz   (25.100, 22.950) -> (31.500, 22.950)  w = 0.60

不需要 In2.Cu 桥段：顶端落在既有 F.Cu 主干 (31.5,1.5)->(31.5,23) 的侧边，
一段水平线就到。线宽 1.60 与顶端 y=22.85 的取舍理由见下部几何常量处的
注释（J2 的两个 np_thru_hole 定位孔 H6/H7 决定了走廊上限 1.70 mm）。

网络名不是猜的：先从板子现有的 F.Cu 底轨 (17.05,1.5)->(31.5,1.5) w=0.8 读出
网络名，断言它含 "3V3" 且全板唯一，再沿用同一个 netcode。

两个必须知道的 pcbnew 行为（都用探针脚本实测过，不是文档推断）：

  * `SetLayer(top)` 之前必须先 `SetBottomLayer(bot)`。实测本构建里
    `SetLayer(In1_Cu)` 之后再 `SetBottomLayer(In2_Cu)` 会把 top 层静默重置成
    F.Cu(GetLayer()==0)，而不是要求的 In1_Cu。本脚本里所有过孔都按
    SetBottomLayer -> SetLayer 的顺序创建。
  * 本板 93 个既有过孔全部是 `(layers "F.Cu" "B.Cu")`（见文本层统计），且
    实测 /PRSNT# 在 (27.8,18.0) 的过孔正是这个层对、又能连上 In1.Cu 上的
    走线 —— 即在本构建里 (F.Cu,B.Cu) 表示"贯穿全部四层铜"。新过孔沿用同一
    约定，不需要 In2.Cu 桥接。

用法：
    export PCIE_M2_KICAD_PYTHON=1
    export PCIE_M2_KICAD_CLI=/usr/bin/kicad-cli
    python3 tools/implement_r9_dual_feed.py
"""
from __future__ import annotations

import os
import re
import sys

from kicad_runtime import ensure_pcbnew

ensure_pcbnew()
import pcbnew

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(REPO, "PCIe_to_M2.kicad_pcb")

F_Cu = pcbnew.F_Cu
B_Cu = pcbnew.B_Cu
In1_Cu = pcbnew.In1_Cu

VIAD, VIADRILL = 0.6, 0.3
TRUNK_W = 1.60
STUB_W = 0.6
NET_HINT = "3V3"

# ---- 几何 ------------------------------------------------------------------
# x=33.25 的原方案与 x=26.20 的修正方案都不可行：J2 的两个定位孔
#   H6  (26.85, 24.00)  np_thru_hole  drill 1.10  -> r = 0.55
#   H7  (26.85,  4.00)  np_thru_hole  drill 1.60  -> r = 0.80
# 是 J2 封装内的 (pad ... np_thru_hole ...)，不是 (via ...)，所以任何只统计
# (via ...) 条目的走廊扫描都看不见它们。它们把 x=26.20 的 2.0 mm 主干判成
# 8 条 DRC error。见 tools/r9_binding_scan.py。
#
# 走廊约束（两侧都吃满 0.100 mm 的 JLC 内层最小间距）：
#   H7            : x_c + w/2 <= 26.85 - 0.80 - 0.10 = 25.95
#   /+12V 对角线  : x_c - w/2 >= 23.75 + 0.40 + 0.10 = 24.25
#                => w <= 1.70 mm，等号成立时 x_c = 25.10（恰为 24.25 与
#                   25.95 的中点，两侧净距恒等 = 0.95 - w/2）。
#
# 线宽选型在 w = 1.60 mm，而不是 1.70 的理论上限：
#   电学（当时由 tools/r9_electrical_check.py 复算，脚本已删除，
#   `git log --oneline -- tools/r9_electrical_check.py` 追溯）:
#     1.60 -> 0.4562 A (91.2 %),
#     1.65 -> 0.4547 A (90.9 %), 2.00 -> 0.4451 A (89.0 %) —— 差 0.15 %,
#     远不足以补偿机械余量的损失。
#   机械：1.60 时 H7 与 /+12V 对角线净距各 0.150 mm；1.70 时各 0.100 mm，
#     恰好压在 JLC 内层最小值上，无钻刀公差容差。
#   板上既有设计的 H7 最近铜净距为 +1.300 mm，本方案 0.150 mm 已明显更紧；
#     再紧到 0.100 没有意义。
#
# 顶端取 y = 22.95，而不是既有主干端点 23.00：
#   H6 孔圆 y 范围 [23.45, 24.55]。y=23.00 的短接铜带 y[22.70,23.30] 对 H6
#   净距仅 +0.150 mm；下移到 y=22.95 (铜带 y[22.65,23.25]) 提到 +0.200 mm，
#   代价仅是主干短 0.05 mm（电阻更低）。短接 x 终点 31.50 仍在既有主干
#   (31.5,1.5)->(31.5,23) w=0.8 的铜带 x[31.10,31.90] 内，连接不变。
#
#   但 y 也不能再往下取：B.Cu 上有一条 /PET3_P（PCIe TX 差分对）从
#   (16.5077, 22.3549) 水平延伸到 (76.00, 22.3549)，w=0.158，其铜带上边缘在
#   y=22.4339。该网络带 0.1270 mm 的本地间距要求，故 via B 的 pad 下边缘
#   (y-0.30) 必须 >= 22.4339 + 0.1270 = 22.5609，即 y >= 22.861。
#   取 y=22.95 留 0.089 mm 余量（实测净距 +0.216 mm）。
X_T = 25.10          # 主干中心线
Y_BOT = 1.500        # 落在既有 F.Cu 底部铜轨 (17.05,1.5)->(31.5,1.5) w=0.8
Y_TOP = 22.950       # 顶端短接所在 y（H6 净距 +0.200，/PET3_P 净距 +0.216）
X_SPINE = 31.500     # 既有 F.Cu 主干中心线（第二路馈入的落点）

SEG_RE = re.compile(
    r"\(segment\s*\(start\s+(-?[\d.]+)\s+(-?[\d.]+)\)\s*\(end\s+(-?[\d.]+)\s+(-?[\d.]+)\)"
    r"\s*\(width\s+([\d.]+)\)\s*\(layer\s+\"([^\"]+)\"\)\s*\(net\s+\"([^\"]+)\"\)"
)
VIA_RE = re.compile(
    r"\(via\s*\(at\s+(-?[\d.]+)\s+(-?[\d.]+)\)\s*\(size\s+([\d.]+)\)\s*\(drill\s+([\d.]+)\)"
    r"\s*\(layers\s+\"([^\"]+)\"\s+\"([^\"]+)\"\)\s*\(net\s+\"([^\"]+)\"\)"
)

NEW_SEGS = [
    ("trunk",  X_T,     Y_BOT, X_T,     Y_TOP,   TRUNK_W, "In1.Cu"),
    ("horiz",  X_T,     Y_TOP, X_SPINE, Y_TOP,   STUB_W,  "F.Cu"),
]
NEW_VIAS = [
    ("via A", X_T, Y_BOT),
    ("via B", X_T, Y_TOP),
]


def seg_key(x1, y1, x2, y2, w, layer, net):
    xs = sorted((round(x1, 4), round(x2, 4)))
    ys = sorted((round(y1, 4), round(y2, 4)))
    return (min(xs[0], xs[1]), min(ys[0], ys[1]),
            max(xs[0], xs[1]), max(ys[0], ys[1]), round(w, 4), layer, net)


def via_key(x, y, size, drill, l1, l2, net):
    return (round(x, 4), round(y, 4), round(size, 4), round(drill, 4),
            tuple(sorted((l1, l2))), net)


def snapshot(path: str):
    with open(path, encoding="utf-8") as fh:
        txt = fh.read()
    segs, vias = [], []
    for m in SEG_RE.finditer(txt):
        x1, y1, x2, y2, w, lyr, net = m.groups()
        segs.append(seg_key(float(x1), float(y1), float(x2), float(y2),
                            float(w), lyr, net))
    for m in VIA_RE.finditer(txt):
        x, y, size, drill, l1, l2, net = m.groups()
        vias.append(via_key(float(x), float(y), float(size), float(drill),
                            l1, l2, net))
    return sorted(segs), sorted(vias)


def main() -> int:
    print("=" * 74)
    print("R9-①  dual-feed implementation")
    print("=" * 74)

    before_segs, before_vias = snapshot(PCB)
    print(f"before: {len(before_segs)} segments, {len(before_vias)} vias")

    board = pcbnew.LoadBoard(PCB)
    nets = board.GetNetsByName()
    net_by_code = {n.GetNetCode(): str(k) for k, n in nets.items()}

    def nname(code: int) -> str:
        return net_by_code.get(code, "")

    hit = [str(k) for k in nets if NET_HINT in str(k)]
    if len(hit) != 1:
        print(f"ABORT: expected exactly 1 net containing {NET_HINT!r}, "
              f"found {hit}")
        return 1
    netname = hit[0]
    netcode = nets[hit[0]].GetNetCode()
    print(f"net from board : {netname!r}  netcode={netcode}")
    if netcode <= 0:
        print("ABORT: netcode <= 0")
        return 1

    # ---- refuse to double-apply -------------------------------------------------
    existing_segs = set()
    existing_vias = set()
    for t in board.GetTracks():
        if isinstance(t, pcbnew.PCB_TRACK):
            st, en = t.GetStart(), t.GetEnd()
            existing_segs.add(seg_key(st.x * 1e-6, st.y * 1e-6,
                                      en.x * 1e-6, en.y * 1e-6,
                                      t.GetWidth() * 1e-6,
                                      board.GetLayerName(t.GetLayer()),
                                      nname(t.GetNetCode())))
        elif isinstance(t, pcbnew.PCB_VIA):
            p = t.GetPosition()
            existing_vias.add(via_key(p.x * 1e-6, p.y * 1e-6,
                                      t.GetWidth(F_Cu) * 1e-6,
                                      t.GetDrillWidth() * 1e-6,
                                      board.GetLayerName(t.GetLayer()),
                                      board.GetLayerName(t.BottomLayer()),
                                      nname(t.GetNetCode())))
    want_segs = [seg_key(x1, y1, x2, y2, w, lyr, netname)
                 for (_n, x1, y1, x2, y2, w, lyr) in NEW_SEGS]
    want_vias = [via_key(x, y, VIAD, VIADRILL, "F.Cu", "B.Cu", netname)
                 for (_n, x, y) in NEW_VIAS]
    already = [s for s in want_segs if s in existing_segs] + \
              [v for v in want_vias if v in existing_vias]
    if already:
        print(f"ABORT: {len(already)} of the new elements already exist "
              f"(board looks partially applied): {already}")
        return 1
    print("board is clean: none of the 5 new elements present yet")

    # ---- build the copper ------------------------------------------------------
    def add_track(x1, y1, x2, y2, w, layer):
        t = pcbnew.PCB_TRACK(board, pcbnew.PCB_TRACE_T)
        t.SetStart(pcbnew.VECTOR2I(int(x1 * 1e6), int(y1 * 1e6)))
        t.SetEnd(pcbnew.VECTOR2I(int(x2 * 1e6), int(y2 * 1e6)))
        t.SetWidth(int(w * 1e6))
        t.SetLayer(layer)
        t.SetNetCode(netcode)
        board.Add(t)
        return t

    def add_via(x, y):
        v = pcbnew.PCB_VIA(board)
        p = pcbnew.VECTOR2I(int(x * 1e6), int(y * 1e6))
        v.SetStart(p)
        v.SetEnd(p)
        v.SetWidth(int(VIAD * 1e6))
        v.SetDrill(int(VIADRILL * 1e6))
        v.SetNetCode(netcode)
        v.SetBottomLayer(B_Cu)          # MUST come before SetLayer
        v.SetLayer(F_Cu)
        board.Add(v)
        return v

    a = add_via(*NEW_VIAS[0][1:])
    print(f"  via A @({NEW_VIAS[0][1]},{NEW_VIAS[0][2]}) "
          f"GetLayer={a.GetLayer()} BottomLayer={a.BottomLayer()} "
          f"netcode={a.GetNetCode()}")
    tr = add_track(X_T, Y_BOT, X_T, Y_TOP, TRUNK_W, In1_Cu)
    print(f"  trunk  ({X_T},{Y_BOT})->({X_T},{Y_TOP}) w={TRUNK_W} "
          f"layer={tr.GetLayer()} (In1_Cu={In1_Cu}) netcode={tr.GetNetCode()}")
    b_ = add_via(*NEW_VIAS[1][1:])
    print(f"  via B @({NEW_VIAS[1][1]},{NEW_VIAS[1][2]}) "
          f"GetLayer={b_.GetLayer()} BottomLayer={b_.BottomLayer()} "
          f"netcode={b_.GetNetCode()}")
    h = add_track(X_T, Y_TOP, X_SPINE, Y_TOP, STUB_W, F_Cu)
    print(f"  horiz  ({X_T},{Y_TOP})->({X_SPINE},{Y_TOP}) w={STUB_W} "
          f"layer={h.GetLayer()} (F_Cu={F_Cu}) netcode={h.GetNetCode()}")

    board.Save(PCB)
    print(f"\nsaved -> {PCB}")

    # ---- diff the saved file against the pre-edit snapshot ---------------------
    after_segs, after_vias = snapshot(PCB)
    print(f"after : {len(after_segs)} segments (+{len(after_segs)-len(before_segs)}), "
          f"{len(after_vias)} vias (+{len(after_vias)-len(before_vias)})")

    added_s = [s for s in after_segs if s not in before_segs]
    removed_s = [s for s in before_segs if s not in after_segs]
    added_v = [x for x in after_vias if x not in before_vias]
    removed_v = [x for x in before_vias if x not in after_vias]
    print(f"\nsegments added   ({len(added_s)}):")
    for s in added_s:
        print(f"   bbox x[{s[0]:.3f},{s[2]:.3f}] y[{s[1]:.3f},{s[3]:.3f}] "
              f"w={s[4]} {s[5]} {s[6]}")
    print(f"segments removed ({len(removed_s)}):", removed_s)
    print(f"vias added       ({len(added_v)}):")
    for x in added_v:
        print(f"   ({x[0]:.3f},{x[1]:.3f}) size={x[2]} drill={x[3]} {x[4]} {x[5]}")
    print(f"vias removed     ({len(removed_v)}):", removed_v)

    problems = []
    if removed_s or removed_v:
        problems.append("an existing element disappeared")
    if len(added_s) != 2:
        problems.append(f"expected 2 new segments, got {len(added_s)}")
    if len(added_v) != 2:
        problems.append(f"expected 2 new vias, got {len(added_v)}")
    for s in want_segs:
        if s not in added_s:
            problems.append(f"new segment {s} not found in the saved file")
    for x in want_vias:
        if x not in added_v:
            problems.append(f"new via {x} not found in the saved file")

    print("\n" + "=" * 74)
    if problems:
        for p in problems:
            print(f"  [FAIL] {p}")
        print("IMPL RESULT: FAIL")
        print("=" * 74)
        return 1
    print(f"  {len(NEW_SEGS)} 段 + {len(NEW_VIAS)} via 写入，0 处既有元素被修改")
    print("IMPL RESULT: OK")
    print("=" * 74)
    return 0


if __name__ == "__main__":
    sys.exit(main())
