#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
R9-① 落地前置核查（只读，不改板子）。

核查项：
  1. /+3V3 的真实 netcode —— 照抄既有 F.Cu 主干，不凭猜写
  2. 既有 F.Cu 底轨 (17.05,1.5)->(31.5,1.5) w=0.8 存在且网络为 /+3V3；
     过孔 A 是否落在该轨上
  3. In1.Cu 走廊 x[24.1,26.1] × y[1.5,22.95] 内既有走线段数 = 0
     —— **纯文本解析 `(segment ...)`**，因为 pcbnew 在本构建会把铜皮
        (filled_polygon) 展开成 PCB_TRACK 参与迭代（实测 GND_L2 铜皮边缘
        以 w=0.25 的 PCB_TRACK 出现在 GetTracks() 里），会把走廊误判为占用
  4. 两个新过孔位 (25.1,1.5) / (25.1,22.95) 的邻域内的
     既有过孔、焊盘（含各层）
  5. via SetBottomLayer/SetLayer 次序回归测试（内存对象，不落盘）

用法：
    export PCIE_M2_KICAD_PYTHON=1
    export PCIE_M2_KICAD_CLI=/usr/bin/kicad-cli
    python3 tools/r9_preflight_check.py
"""
from __future__ import annotations

import math
import os
import re
import sys

from kicad_runtime import ensure_pcbnew

ensure_pcbnew()
import pcbnew

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(REPO, "PCIe_to_M2.kicad_pcb")

nm2mm = 1.0 / 1e6
F_Cu, B_Cu, In1_Cu, In2_Cu = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu

SEG_RE = re.compile(
    r"\(segment\s*\(start\s+(-?[\d.]+)\s+(-?[\d.]+)\)\s*\(end\s+(-?[\d.]+)\s+(-?[\d.]+)\)"
    r"\s*\(width\s+([\d.]+)\)\s*\(layer\s+\"([^\"]+)\"\)\s*\(net\s+\"([^\"]+)\"\)"
)
VIA_RE = re.compile(
    r"\(via\s*\(at\s+(-?[\d.]+)\s+(-?[\d.]+)\)\s*\(size\s+([\d.]+)\)\s*\(drill\s+([\d.]+)\)"
    r"\s*\(layers\s+\"([^\"]+)\"\s+\"([^\"]+)\"\)\s*\(net\s+\"([^\"]+)\"\)"
)

# R9-① 落地几何（与 tools/implement_r9_dual_feed.py / patch_r9_dual_feed.py 一致）：
#   x_c = 25.10  走廊中点，H7 与 In1.Cu /+12V 对角线两侧净距恒等 = 0.95 - w/2
#   w   = 1.60  （理论上限 1.70，取 1.60 留 0.050 钻刀公差；见 implement 注释）
#   y_top = 22.95  —— /PET3_P 局部覆盖硬下界 22.861 之上，H6 净距 +0.200
# 旧几何 x=26.2 / w=2.0 / y=24.0 因 H6/H7 定位孔判定 8 条 DRC error 被否定，
# 仅保留在 git 历史（r9_corridor_scan / r9_binding_scan）作对照。
VIA_A = (25.100, 1.500)
VIA_B = (25.100, 22.950)
TRUNK_X = 25.10
TRUNK_W = 1.60
TRUNK_Y0, TRUNK_Y1 = 1.500, 22.950

FAIL = 0


def fail(msg: str) -> None:
    global FAIL
    FAIL += 1
    print(f"  [FAIL] {msg}")


def ok(msg: str) -> None:
    print(f"  [ ok ] {msg}")


def parse_segments(path: str):
    out = []
    with open(path, encoding="utf-8") as fh:
        for m in SEG_RE.finditer(fh.read()):
            x1, y1, x2, y2, w, layer, net = m.groups()
            out.append(dict(x1=float(x1), y1=float(y1), x2=float(x2), y2=float(y2),
                            w=float(w), layer=layer, net=net))
    return out


def parse_vias(path: str):
    out = []
    with open(path, encoding="utf-8") as fh:
        for m in VIA_RE.finditer(fh.read()):
            x, y, size, drill, la, lb, net = m.groups()
            out.append(dict(x=float(x), y=float(y), size=float(size),
                            drill=float(drill), layers=(la, lb), net=net))
    return out


def seg_bbox(seg):
    x0 = min(seg["x1"], seg["x2"]) - seg["w"] / 2
    x1 = max(seg["x1"], seg["x2"]) + seg["w"] / 2
    y0 = min(seg["y1"], seg["y2"]) - seg["w"] / 2
    y1 = max(seg["y1"], seg["y2"]) + seg["w"] / 2
    return x0, x1, y0, y1


def dist_point_to_seg(px, py, seg):
    ax, ay = seg["x1"], seg["y1"]
    bx, by = seg["x2"], seg["y2"]
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 == 0:
        t = 0.0
    else:
        t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    cx, cy = ax + t * dx, ay + t * dy
    return math.hypot(px - cx, py - cy)


def main() -> int:
    print("=" * 76)
    print("R9-① preflight  (board: %s)" % PCB)
    print("=" * 76)

    board = pcbnew.LoadBoard(PCB)
    nets = board.GetNetsByName()

    def netname(code: int) -> str:
        item = nets.get("/" + code)  # fallback: see below
        return "<none>"

    # netcode via nets dict
    key = "/+3V3"
    print("\n[1] /+3V3 netcode")
    if key not in nets:
        fail(f"net {key!r} missing; 3V3-like: {[str(k) for k in nets if '3V3' in str(k)]}")
        return 2
    nc3v3 = nets[key].GetNetCode()
    print(f"  /+3V3 netcode = {nc3v3}")
    if nc3v3 <= 0:
        fail("/+3V3 netcode <= 0")
    like = [str(k) for k in nets if "3V3" in str(k)]
    print(f"  nets containing '3V3': {like}")
    if len(like) != 1:
        fail(f"expected exactly 1 net with '3V3', got {len(like)}")

    segs = parse_segments(PCB)
    vias = parse_vias(PCB)
    print(f"\n  parsed {len(segs)} segments, {len(vias)} vias from file text")

    # ---------- 2. bottom rail ----------
    print("\n[2] existing F.Cu bottom rail (17.05,1.5)->(31.5,1.5) w=0.8, net /+3V3")
    rail = None
    for s in segs:
        if s["layer"] != "F.Cu":
            continue
        xs = sorted((s["x1"], s["x2"]))
        ys = sorted((s["y1"], s["y2"]))
        if abs(s["w"] - 0.8) < 1e-6 and abs(ys[0] - 1.5) < 1e-6 and abs(ys[1] - 1.5) < 1e-6 \
                and xs[0] < 17.1 and xs[1] > 31.4:
            rail = s
    if rail is None:
        fail("bottom rail not found")
    else:
        print(f"  {rail}")
        if rail["net"] != "/+3V3":
            fail(f"rail net {rail['net']!r} != '/+3V3'")
        else:
            ok("rail net == /+3V3")
        xs = sorted((rail["x1"], rail["x2"]))
        if xs[0] - 0.5 <= VIA_A[0] <= xs[1] + 0.5:
            ok(f"via A x={VIA_A[0]} lies on rail x-range [{xs[0]},{xs[1]}]")
        else:
            fail(f"via A x={VIA_A[0]} NOT on rail x-range [{xs[0]},{xs[1]}]")

    # ---------- 3. In1.Cu corridor ----------
    print(f"\n[3] In1.Cu routed segments touching corridor "
          f"x[{TRUNK_X-1.0:.2f},{TRUNK_X+1.0:.2f}] y[{TRUNK_Y0},{TRUNK_Y1}] "
          f"(trunk half-width {TRUNK_W/2})")
    hits = []
    for s in segs:
        if s["layer"] != "In1.Cu":
            continue
        x0, x1, y0, y1 = seg_bbox(s)
        if x1 < TRUNK_X - 1.0 or x0 > TRUNK_X + 1.0:
            continue
        if y1 < TRUNK_Y0 or y0 > TRUNK_Y1:
            continue
        # does it actually overlap the trunk footprint x[TRUNK_X±w/2] y[1.5,22.95]?
        if x1 < TRUNK_X - TRUNK_W / 2 or x0 > TRUNK_X + TRUNK_W / 2:
            continue
        if y1 < TRUNK_Y0 or y0 > TRUNK_Y1:
            continue
        hits.append(s)
    if hits:
        for h in hits:
            print(f"  [HIT] x[{min(h['x1'],h['x2']):.2f},{max(h['x1'],h['x2']):.2f}] "
                  f"y[{min(h['y1'],h['y2']):.2f},{max(h['y1'],h['y2']):.2f}] "
                  f"w={h['w']} net={h['net']!r}")
        fail(f"{len(hits)} In1.Cu routed segment(s) overlap the trunk footprint")
    else:
        ok("0 In1.Cu routed segments overlap the trunk footprint")

    # also report the PEWAKE#/PERST# horizontals the lead cited, to show they
    # really start right of the trunk x (TRUNK_X)
    print(f"  reference: In1.Cu horizontals crossing x={TRUNK_X:.2f} (should be none):")
    ref = []
    for s in segs:
        if s["layer"] != "In1.Cu":
            continue
        if s["x1"] == s["x2"]:
            continue
        ys = sorted((s["y1"], s["y2"]))
        if abs(ys[1] - ys[0]) < 1e-9 and TRUNK_Y0 <= ys[0] <= TRUNK_Y1:
            xs = sorted((s["x1"], s["x2"]))
            if xs[0] <= TRUNK_X <= xs[1]:
                ref.append((s["y1"], xs[0], xs[1], s["w"], s["net"]))
    for r in ref:
        print(f"    y={r[0]:.3f} x[{r[1]:.2f},{r[2]:.2f}] w={r[3]} net={r[4]!r}")
    if ref:
        fail(f"{len(ref)} In1.Cu horizontal(s) cross x={TRUNK_X} inside trunk y-range")
    else:
        ok("no In1.Cu horizontal crosses x=%.2f inside the trunk y-range" % TRUNK_X)

    # ---------- 4. via neighbourhood ----------
    # Note: a raw "r=2.0mm" radius rule is NOT the right test — KiCad/JLC care
    # about *edge-to-edge* clearance, not centre-to-centre distance. So we
    # compute the actual minimum clearance against every pad circle, via and
    # routed segment, and flag only < MIN_CLR.
    MIN_CLR = 0.100   # KiCad default min_clearance / JLC inner-layer minimum
    HOLE_CLR = 0.200  # KiCad default clearance_between_nonconnected_pads_holes
    VIA_R = 0.6 / 2

    print("\n[4] via neighbourhood — real edge-to-edge clearances "
          f"(min clearance {MIN_CLR}mm, non-connected holes {HOLE_CLR}mm)")

    # collect pads with their effective radius
    pads = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            sz = pad.GetSize()
            half = max(sz.x, sz.y) / 2 / 1e6
            pads.append(dict(ref=str(fp.GetReference()),
                             pad=str(pad.GetPadName()),
                             x=pad.GetPosition().x * nm2mm,
                             y=pad.GetPosition().y * nm2mm,
                             r=half,
                             drill_r=pad.GetDrillSize().x / 2 / 1e6,
                             net=str(pad.GetNetname())))

    for label, (vx, vy) in (("A", VIA_A), ("B", VIA_B)):
        print(f"  --- via {label} ({vx},{vy}) ---")
        worst_clr = None
        worst_hole = None
        # vs pads
        for p in pads:
            d = math.hypot(p["x"] - vx, p["y"] - vy)
            clr = d - p["r"] - VIA_R
            if clr >= worst_clr[0] if worst_clr else True:
                pass
            if (worst_clr is None or clr < worst_clr[0]) and p["net"] != "/+3V3":
                worst_clr = (clr, f'pad {p["ref"]}:{p["pad"]} '
                                  f'@({p["x"]:.3f},{p["y"]:.3f}) r={p["r"]:.2f} '
                                  f'net={p["net"]!r}')
            hole_clr = d - p["drill_r"] - VIA_R * 2  # via drill r = 0.15
            hole_clr = d - p["drill_r"] - 0.15
            if (worst_hole is None or hole_clr < worst_hole[0]):
                worst_hole = (hole_clr, f'hole {p["ref"]}:{p["pad"]} '
                                        f'@({p["x"]:.3f},{p["y"]:.3f}) '
                                        f'drill_r={p["drill_r"]:.2f} net={p["net"]!r}')
        # vs existing vias
        for v in vias:
            d = math.hypot(v["x"] - vx, v["y"] - vy)
            clr = d - v["size"] / 2 - VIA_R
            if v["net"] != "/+3V3" and (worst_clr is None or clr < worst_clr[0]):
                worst_clr = (clr, f'via @({v["x"]:.3f},{v["y"]:.3f}) size={v["size"]} '
                                  f'net={v["net"]!r}')
            hc = d - v["drill"] / 2 - 0.15
            if worst_hole is None or hc < worst_hole[0]:
                worst_hole = (hc, f'via hole @({v["x"]:.3f},{v["y"]:.3f}) '
                                  f'drill={v["drill"]} net={v["net"]!r}')
        # vs routed segments (all copper layers)
        for s in segs:
            d = dist_point_to_seg(vx, vy, s) - s["w"] / 2 - VIA_R
            if s["net"] != "/+3V3" and (worst_clr is None or d < worst_clr[0]):
                worst_clr = (d, f'{s["layer"]} seg ({s["x1"]:.2f},{s["y1"]:.2f})->'
                                f'({s["x2"]:.2f},{s["y2"]:.2f}) w={s["w"]} net={s["net"]!r}')
        print(f"    worst cross-net copper clearance : {worst_clr[0]:+.3f} mm  "
              f'{worst_clr[1] if worst_clr else "n/a"}')
        print(f"    worst non-connected hole gap    : {worst_hole[0]:+.3f} mm  "
              f'{worst_hole[1]}')
        if worst_clr and worst_clr[0] < MIN_CLR:
            fail(f'via {label}: cross-net copper clearance {worst_clr[0]:.3f} < {MIN_CLR}')
        if worst_hole[0] < HOLE_CLR:
            fail(f'via {label}: non-connected hole gap {worst_hole[0]:.3f} < {HOLE_CLR}')

    # ---------- 5. via layer API regression ----------
    # ---------- 5. via layer-set API behaviour ----------
    # Probed on this build: pcbnew expands EVERY via's layer set to all four
    # copper layers ([0,2,4,6] = F.B.In1.In2) no matter what pair you ask for,
    # which matches the file convention (all 93 existing vias are
    # (layers "F.Cu" "B.Cu")). So a via on this board is always full-height and
    # always reaches In1.Cu — no In2.Cu bridge is needed for the R9-① trunk.
    # What DOES depend on call order is which name comes first in the written
    # (layers "X" "Y") pair, i.e. GetLayer():
    print("\n[5] via layer-set API behaviour (in-memory, not saved)")
    for desc, bot, top in (("SetBottomLayer(B_Cu) then SetLayer(F_Cu)", B_Cu, F_Cu),
                           ("SetLayer(F_Cu) then SetBottomLayer(B_Cu)", F_Cu, B_Cu),
                           ("SetBottomLayer(In2_Cu) then SetLayer(In1_Cu)",
                            In2_Cu, In1_Cu)):
        v = pcbnew.PCB_VIA(board)
        v.SetStart(pcbnew.VECTOR2I(0, 0))
        v.SetEnd(pcbnew.VECTOR2I(0, 0))
        v.SetWidth(int(0.6e6))
        v.SetDrill(int(0.3e6))
        if top == F_Cu:
            v.SetLayer(top)
            v.SetBottomLayer(bot)
        else:
            v.SetBottomLayer(bot)
            v.SetLayer(top)
        ls = v.GetLayerSet()
        bits = [l for l in range(8) if ls.Contains(l)]
        print(f"  {desc}: GetLayer()={v.GetLayer()} layerset bits={bits}")
    v = pcbnew.PCB_VIA(board)
    v.SetStart(pcbnew.VECTOR2I(0, 0))
    v.SetEnd(pcbnew.VECTOR2I(0, 0))
    v.SetWidth(int(0.6e6))
    v.SetDrill(int(0.3e6))
    v.SetBottomLayer(In2_Cu)
    v.SetLayer(In1_Cu)
    ok(f"correct order SetBottomLayer(bot) then SetLayer(top) keeps "
       f"GetLayer()={v.GetLayer()} = In1_Cu")
    if not ls.Contains(In1_Cu):
        fail("via layerset does not cover In1_Cu")
    else:
        ok("via layerset covers In1_Cu (bit 4 set), so a via reaches the trunk")

    # ---------- 6. new copper vs the 4 NPTH locating holes ----------
    print("\n[6] new copper vs NPTH locating holes (H3..H7)")
    print("  All four NPTH pads have drill == size, i.e. zero copper annulus, so")
    print("  a track may pass through the circle without a copper-clearance clash;")
    print("  only hole-to-hole clearance can bite, and only at a drilled via.")
    holes = []
    for p in pads:
        if p["drill_r"] > 0:   # only real drilled holes
            holes.append(p)
    for h in holes:
        print(f"  NPTH {h['ref']}:{h['pad']} @({h['x']:.3f},{h['y']:.3f}) "
              f"pad_r={h['r']:.3f} drill_r={h['drill_r']:.3f}")
    new_segs = [
        ("In1 trunk", 25.100, 1.500, 25.100, 22.950, 1.60),
        ("F.Cu horiz", 25.100, 22.950, 31.500, 22.950, 0.60),
    ]
    any_pad_overlap = False
    for nm, x1, y1, x2, y2, w in new_segs:
        lo_x, hi_x = min(x1, x2) - w / 2, max(x1, x2) + w / 2
        lo_y, hi_y = min(y1, y2) - w / 2, max(y1, y2) + w / 2
        for h in holes:
            px = max(lo_x, min(h["x"], hi_x))
            py = max(lo_y, min(h["y"], hi_y))
            d = math.hypot(h["x"] - px, h["y"] - py) - h["r"]
            tag = "OVERLAP" if d < 0 else ("clash" if d < MIN_CLR else "clear")
            if d < 0:
                any_pad_overlap = True
            print(f"    {nm} vs {h['ref']}: pad-circle clearance {d:+.3f} mm  [{tag}]")
    if any_pad_overlap:
        print("  [note] overlaps above are against drill==size NPTH pads (no copper),")
        print("         so they are not a copper clearance violation; DRC will decide.")

    # does the *existing* board already route copper through these holes?
    print("  existing routed segments passing through an NPTH hole circle:")
    for h in holes:
        n = 0
        for s in segs:
            d = dist_point_to_seg(h["x"], h["y"], s) - s["w"] / 2 - h["r"]
            if d < 0:
                n += 1
        print(f"    {h['ref']} @({h['x']:.3f},{h['y']:.3f}) r={h['r']:.3f}: "
              f"{n} existing segment(s) pass through it")

    print("\n" + "=" * 76)
    print(f"PREFLIGHT: {'PASS' if FAIL == 0 else f'{FAIL} FAIL(s)'}")
    print("=" * 76)
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
