#!/usr/bin/env python3
"""归档复测：SW 节点走线与 RPEDET1 上拉取电的几何度量。

本脚本只读 PCB，不修改任何设计文件。用于 `docs/archive/declined_optimizations/`
归档文档中的全部数值复现：

  * `/SW` 网络：总长、按层长度、过孔数、分段明细、连接的焊盘；
  * `x∈[3.2,7.2] y∈[9.2,15.6]` 的 F.Cu 走廊占用扫描（评估「SW 改正面」的让位空间）；
  * `RPEDET1`：焊盘位置/网络、`/+3V3` 侧取电走线、到最近 `+3V3` 焊盘的距离排序；
  * `/PEDET` 侧走线与 J2 pin 69 的距离。

运行（Linux，pcbnew 走系统 dist-packages）：

    PCIE_M2_KICAD_PYTHON=1 python3 tools/measure_sw_and_pedet.py [PCB 路径]

坐标单位均为 mm（pcbnew 内部为 nm，脚本已换算）。
"""

from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

KICAD_ROOT = Path("/Applications/KiCad/KiCad.app/Contents")
KICAD_PYTHON = KICAD_ROOT / "Frameworks/Python.framework/Versions/3.9/bin/python3.9"
KICAD_SITE = KICAD_ROOT / "Frameworks/Python.framework/Versions/3.9/lib/python3.9/site-packages"
if os.environ.get("PCIE_M2_KICAD_PYTHON") != "1":
    if not KICAD_PYTHON.exists():
        raise SystemExit(
            "KiCad Python not found. 请在装有 KiCad 的机器上运行，或设置 PCIE_M2_KICAD_PYTHON=1 使用系统 pcbnew。"
        )
    env = dict(os.environ, PCIE_M2_KICAD_PYTHON="1")
    os.execve(str(KICAD_PYTHON), [str(KICAD_PYTHON), *sys.argv], env)
sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402
from kicad_net_names import find_net, net_of  # noqa: E402

NM = 1_000_000.0
CORRIDOR = (3.2, 7.2, 9.2, 15.6)  # xmin, xmax, ymin, ymax


def mm(value: int) -> float:
    return value / NM


def point_mm(vec) -> tuple[float, float]:
    return (round(mm(vec.x), 4), round(mm(vec.y), 4))


def dist(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def layer_name(item) -> str:
    return item.GetLayerName() or str(item.GetLayer())


def collect_tracks(board, net=None):
    tracks, vias = [], []
    for item in board.GetTracks():
        if net is not None and item.GetNetCode() != net.GetNetCode():
            continue
        if item.Type() == pcbnew.PCB_VIA_T:
            vias.append(item)
        else:
            tracks.append(item)
    return tracks, vias


def in_corridor(p: tuple[float, float]) -> bool:
    xmin, xmax, ymin, ymax = CORRIDOR
    return xmin <= p[0] <= xmax and ymin <= p[1] <= ymax


def section_sw(board) -> None:
    net = find_net(board, "SW")
    print("## 1. /SW 网络几何")
    if net is None:
        print("   ！！ 未找到 /SW 网络")
        return
    tracks, vias = collect_tracks(board, net)
    total = sum(t.GetLength() for t in tracks) / NM
    per_layer: dict[str, float] = {}
    for t in tracks:
        per_layer[layer_name(t)] = per_layer.get(layer_name(t), 0.0) + t.GetLength() / NM
    print(f"   网络名（板上）: {net.GetNetname()}   工程名: {net_of(tracks[0]) if tracks else 'SW'}")
    print(f"   总长: {total:.4f} mm  （{len(tracks)} 段走线 + {len(vias)} 个过孔）")
    for name, length in sorted(per_layer.items()):
        print(f"     {name}: {length:.4f} mm")
    print("   分段明细:")
    for t in sorted(tracks, key=lambda i: (layer_name(i), mm(i.GetStart().x), mm(i.GetStart().y))):
        print(
            f"     [{layer_name(t)}] {point_mm(t.GetStart())} -> {point_mm(t.GetEnd())}"
            f"  w={mm(t.GetWidth()):.3f} mm  L={t.GetLength() / NM:.4f} mm"
        )
    for v in sorted(vias, key=lambda i: (mm(i.GetPosition().x), mm(i.GetPosition().y))):
        print(f"     过孔 @ {point_mm(v.GetPosition())}  钻孔={mm(v.GetDrillValue()):.3f} mm  外径={mm(v.GetWidth(pcbnew.F_Cu)):.3f} mm")
    print("   连接焊盘:")
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetCode() == net.GetNetCode():
                print(
                    f"     {fp.GetReference()}.{pad.GetNumber()}  @{point_mm(pad.GetPosition())}"
                    f"  SMD={pad.IsOnLayer(pcbnew.F_Cu) or pad.IsOnLayer(pcbnew.B_Cu)}"
                    f"  层={pcbnew.LayerName(pad.GetLayer()) if not pad.GetLayerSet().Seq() else 'multi'}"
                )


def section_corridor(board) -> None:
    print("")
    print(f"## 2. F.Cu 走廊占用扫描  x∈[{CORRIDOR[0]},{CORRIDOR[1]}] y∈[{CORRIDOR[2]},{CORRIDOR[3]}]")
    net_sw = find_net(board, "SW")
    sw_code = net_sw.GetNetCode() if net_sw is not None else -1
    print("   焊盘:")
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if not pad.IsOnLayer(pcbnew.F_Cu):
                continue
            if in_corridor(point_mm(pad.GetPosition())):
                print(f"     {fp.GetReference()}.{pad.GetNumber()}  @{point_mm(pad.GetPosition())}  net=/{net_of(pad)}")
    print("   走线/过孔（已含 /SW 自身，便于判断让位对象）:")
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            pos = point_mm(t.GetPosition())
            end = pos
            hit = in_corridor(pos)
        else:
            pos, end = point_mm(t.GetStart()), point_mm(t.GetEnd())
            hit = in_corridor(pos) or in_corridor(end)
        if hit and (t.Type() == pcbnew.PCB_VIA_T or t.IsOnLayer(pcbnew.F_Cu)):
            kind = "过孔" if t.Type() == pcbnew.PCB_VIA_T else "走线"
            tag = "  <-- /SW 自身" if t.GetNetCode() == sw_code else ""
            print(
                f"     [{kind}][{layer_name(t)}] /{net_of(t)}  {pos} -> {end}"
                f"  w={mm(t.GetWidth()):.3f} mm{tag}"
            )


def section_rpedet(board) -> None:
    print("")
    print("## 3. RPEDET1 上拉取电")
    fp = board.FindFootprintByReference("RPEDET1")
    if fp is None:
        print("   ！！ 未找到 RPEDET1")
        return
    print(f"   RPEDET1 @{point_mm(fp.GetPosition())}  旋转={fp.GetOrientationDegrees():.1f}°  Value={fp.GetValue()}")
    pads = {}
    for pad in fp.Pads():
        pads[pad.GetNumber()] = pad
        print(f"     pad{pad.GetNumber()} @{point_mm(pad.GetPosition())}  net=/{net_of(pad)}")

    v33 = find_net(board, "+3V3")
    pedet = find_net(board, "PEDET")
    if v33 is None:
        print("   ！！ 未找到 /+3V3 网络")
        return

    pad1 = pads.get("1")
    if pad1 is not None:
        p1 = point_mm(pad1.GetPosition())
        print("   +3V3 侧（pad1）:")
        for t in board.GetTracks():
            if t.GetNetCode() != v33.GetNetCode():
                continue
            if t.Type() == pcbnew.PCB_VIA_T:
                continue
            if dist(point_mm(t.GetStart()), p1) < 1e-6 or dist(point_mm(t.GetEnd()), p1) < 1e-6:
                other = point_mm(t.GetEnd()) if dist(point_mm(t.GetStart()), p1) < 1e-6 else point_mm(t.GetStart())
                print(
                    f"     走线 [{layer_name(t)}] {point_mm(t.GetStart())} -> {point_mm(t.GetEnd())}"
                    f"  w={mm(t.GetWidth()):.3f} mm  L={t.GetLength() / NM:.4f} mm"
                )
        for t in board.GetTracks():
            if t.Type() != pcbnew.PCB_VIA_T or t.GetNetCode() != v33.GetNetCode():
                continue
            vp = point_mm(t.GetPosition())
            if dist(vp, p1) <= 4.0:
                print(f"     近旁 +3V3 过孔 @{vp}  距 pad1 = {dist(vp, p1):.3f} mm")
        print("     到最近 +3V3 焊盘的距离（升序，前 6）:")
        rows = []
        for other_fp in board.GetFootprints():
            for pad in other_fp.Pads():
                if pad.GetNetCode() != v33.GetNetCode():
                    continue
                if other_fp.GetReference() == "RPEDET1":
                    continue
                d = dist(point_mm(pad.GetPosition()), p1)
                rows.append((d, other_fp.GetReference(), pad.GetNumber(), point_mm(pad.GetPosition())))
        for d, ref, num, pos in sorted(rows)[:6]:
            print(f"       {ref}.{num} @{pos}   {d:.3f} mm")

    if pedet is not None:
        pad2 = pads.get("2")
        p2 = point_mm(pad2.GetPosition()) if pad2 is not None else None
        print("   /PEDET 侧（pad2）:")
        for t in board.GetTracks():
            if t.GetNetCode() != pedet.GetNetCode() or t.Type() == pcbnew.PCB_VIA_T:
                continue
            if p2 is not None and (dist(point_mm(t.GetStart()), p2) < 1e-6 or dist(point_mm(t.GetEnd()), p2) < 1e-6):
                print(
                    f"     走线 [{layer_name(t)}] {point_mm(t.GetStart())} -> {point_mm(t.GetEnd())}"
                    f"  w={mm(t.GetWidth()):.3f} mm  L={t.GetLength() / NM:.4f} mm"
                )
        j2 = board.FindFootprintByReference("J2")
        if j2 is not None and pad2 is not None:
            best = None
            for pad in j2.Pads():
                d = dist(point_mm(pad.GetPosition()), p2)
                if best is None or d < best[0]:
                    best = (d, pad.GetNumber(), point_mm(pad.GetPosition()))
            if best:
                print(f"     最近的 J2 焊盘: pin {best[1]} @{best[2]}  距 pad2 = {best[0]:.3f} mm")


def section_feasibility(board) -> None:
    """「SW 改正面」的让位空间定量检查（只读）。"""
    print("")
    print("## 4. 「SW 改正面」让位空间定量检查")
    u1 = board.FindFootprintByReference("U1")
    cboot = board.FindFootprintByReference("CBOOT1")
    l1 = board.FindFootprintByReference("L1")
    if not (u1 and cboot and l1):
        print("   ！！ 缺少 U1/CBOOT1/L1")
        return

    # 4.1 U1 左列焊盘间距 vs 走线宽度
    pads = {p.GetNumber(): p for p in u1.Pads()}
    col = ["1", "2", "3", "4"]
    print("   U1 左列焊盘（x≈5.1）：")
    for i in range(len(col) - 1):
        a, b = pads[col[i]], pads[col[i + 1]]
        pitch = abs(mm(a.GetPosition().y) - mm(b.GetPosition().y))
        gap = pitch - (mm(a.GetSize().y) + mm(b.GetSize().y)) / 2
        print(
            f"     pad{col[i]}↔pad{col[i+1]}: 中心距 {pitch:.3f} mm，"
            f"焊盘边长 {mm(a.GetSize().y):.3f} mm，净间隙 {gap:.3f} mm"
        )
    clearance = 0.1  # Power 网络类 clearance（PCIe_to_M2.kicad_pro）
    print(f"     走线可穿越所需净宽 = 线宽 + 2×clearance（Power={clearance} mm）")
    for w in (0.8, 0.5, 0.3):
        need = w + 2 * clearance
        print(f"       线宽 {w:.2f} mm → 需 {need:.3f} mm；相邻左列焊盘净间隙 0.720 mm → {'可穿越' if need <= 0.720 else '无法穿越'}")

    # 4.2 走廊内非 /SW 的 F.Cu 铜（让位对象）
    net_sw = find_net(board, "SW")
    sw_code = net_sw.GetNetCode() if net_sw is not None else -1
    print("   走廊内非 /SW 的 F.Cu 铜（改正面时必须处理的让位对象）：")
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T or not t.IsOnLayer(pcbnew.F_Cu):
            continue
        if t.GetNetCode() == sw_code:
            continue
        s, e = point_mm(t.GetStart()), point_mm(t.GetEnd())
        if not (in_corridor(s) or in_corridor(e)):
            continue
        half = mm(t.GetWidth()) / 2
        ymin, ymax = min(s[1], e[1]) - half, max(s[1], e[1]) + half
        print(
            f"     /{net_of(t)}  {s} -> {e}  w={mm(t.GetWidth()):.3f} mm"
            f"  占 y∈[{ymin:.3f},{ymax:.3f}]"
        )

    # 4.3 候选正面路径的直线下界
    p_l1 = point_mm(l1.Pads()[0].GetPosition())
    p_cb = point_mm(cboot.Pads()[1].GetPosition())
    p_u1 = point_mm(u1.Pads()[2].GetPosition())
    cur = sum(t.GetLength() for t in board.GetTracks()
              if t.GetNetCode() == sw_code and t.Type() != pcbnew.PCB_VIA_T) / NM
    print("   候选正面路径长度（直线下界，实际布线只会更长）：")
    print(f"     现状（含 B.Cu 斜段）      : {cur:.4f} mm")
    print(f"     L1.1→CBOOT1.2→U1.3 折线  : {dist(p_l1, p_cb) + dist(p_cb, p_u1):.4f} mm")
    print(f"     L1.1→U1.3 直连          : {dist(p_l1, p_u1):.4f} mm")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pcb", nargs="?", default="PCIe_to_M2.kicad_pcb")
    args = ap.parse_args()
    board = pcbnew.LoadBoard(args.pcb)
    print(f"# 归档复测：{args.pcb}（只读）")
    print("")
    section_sw(board)
    section_corridor(board)
    section_rpedet(board)
    section_feasibility(board)
    return 0


if __name__ == "__main__":
    sys.exit(main())
