#!/usr/bin/env python3
"""几何零漂移证明工具：比较两块 .kicad_pcb 的几何与连接签名。

用途：在只做「元数据」类改动（网络名口径迁移、封装字段同步、属性位设置）的整改前后，
证明铜箔几何、走线、过孔、焊盘与连接关系逐项不变。

签名以「短网络名」为键（去掉 KiCad 根图纸路径前缀 "/"），因此网络名本身的口径迁移
不会计为漂移；但每一段铜、每个焊盘、每个过孔所归属的网络必须逐项一致，
网络集合必须与改动前一一对应。

用法：
    python3 tools/verify_net_rename_zero_drift.py --before A.kicad_pcb --after B.kicad_pcb
    python3 tools/verify_net_rename_zero_drift.py --before-rev HEAD --after PCIe_to_M2.kicad_pcb

退出码：0 = 零漂移；1 = 检出差异（逐条打印）。
"""

from __future__ import annotations

import argparse
import collections
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from kicad_runtime import ensure_pcbnew

ensure_pcbnew()
import pcbnew

CELL = 1_000_000  # nm per mm


def short_net(name: str) -> str:
    """去掉 KiCad 根图纸路径前缀，得到工程网络名。

    只去掉一个且仅当其后不再含 "/" 的前导斜杠；层级路径（"/Sheet1/FOO"）去掉后
    仍带 "/"，不会与任何工程网络名相等，因此不会造成误判为相同。
    """
    if name.startswith("/") and "/" not in name[1:]:
        return name[1:]
    return name


def layer_name(board: pcbnew.BOARD, layer: int) -> str:
    return board.GetLayerName(layer)


def pad_signature(board: pcbnew.BOARD, fp, pad) -> tuple:
    size = pad.GetSize()
    drill = pad.GetDrillSize()
    pos = pad.GetPosition()
    layers = []
    lset = pad.GetLayerSet()
    for layer in board.GetEnabledLayers().Seq():
        if lset.Contains(layer):
            layers.append(layer_name(board, layer))
    return (
        fp.GetReference(),
        pad.GetNumber(),
        int(pos.x),
        int(pos.y),
        int(size.x),
        int(size.y),
        int(pad.GetShape()),
        int(pad.GetAttribute()),
        int(drill.x),
        int(drill.y),
        ",".join(sorted(layers)),
        short_net(pad.GetNetname()),
    )


def polygon_area_mm2(poly) -> float:
    if poly is None:
        return 0.0
    total = 0.0
    for i in range(poly.OutlineCount()):
        total += abs(poly.Outline(i).Area()) / (CELL * CELL)
    return total


def signature(board_path: Path) -> dict:
    board = pcbnew.LoadBoard(str(board_path))

    footprints = []
    meta = {}
    pads = []
    for fp in board.GetFootprints():
        pos = fp.GetPosition()
        ref = fp.GetReference()
        footprints.append(
            (
                ref,
                str(fp.GetFPID().GetLibNickname()) + ":" + str(fp.GetFPID().GetLibItemName()),
                layer_name(board, fp.GetLayer()),
                int(pos.x),
                int(pos.y),
                fp.GetOrientationDegrees(),
                len(list(fp.Pads())),
            )
        )
        meta[ref] = {"attr": int(fp.GetAttributes()), "value": str(fp.GetValue())}
        for pad in fp.Pads():
            pads.append(pad_signature(board, fp, pad))

    tracks = []
    vias = []
    for item in board.GetTracks():
        if isinstance(item, pcbnew.PCB_VIA):
            pos = item.GetPosition()
            vias.append(
                (
                    int(pos.x),
                    int(pos.y),
                    int(item.GetDrillValue()),
                    int(item.GetWidth(pcbnew.F_Cu)),
                    short_net(item.GetNetname()),
                    ",".join(
                        layer_name(board, layer)
                        for layer in board.GetEnabledLayers().Seq()
                        if item.IsOnLayer(layer)
                    ),
                )
            )
            continue
        start = item.GetStart()
        end = item.GetEnd()
        tracks.append(
            (
                layer_name(board, item.GetLayer()),
                short_net(item.GetNetname()),
                int(item.GetWidth()),
                int(start.x),
                int(start.y),
                int(end.x),
                int(end.y),
            )
        )

    track_length_mm = collections.Counter()
    for layer, net, _w, x1, y1, x2, y2 in tracks:
        track_length_mm[(layer, net)] += ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 / CELL

    zones = []
    for zone in board.Zones():
        filled = zone.GetFilledPolysList(zone.GetFirstLayer()) if zone.IsFilled() else None
        layers = sorted(
            layer_name(board, layer)
            for layer in board.GetEnabledLayers().Seq()
            if zone.IsOnLayer(layer)
        )
        zones.append(
            (
                short_net(zone.GetNetname()),
                ",".join(layers),
                round(polygon_area_mm2(filled), 6),
                int(zone.GetOwnClearance(zone.GetFirstLayer())),
                int(zone.GetMinThickness()),
            )
        )

    net_names = sorted(short_net(n.GetNetname()) for n in board.GetNetInfo().NetsByNetcode().values() if n.GetNetname())

    return {
        "board": str(board_path),
        "footprints": sorted(footprints),
        "footprint_meta": meta,
        "pads": sorted(pads),
        "tracks": sorted(tracks),
        "vias": sorted(vias),
        "zones": sorted(zones),
        "track_length_mm": {f"{k[0]}|{k[1]}": round(v, 6) for k, v in sorted(track_length_mm.items())},
        "nets": net_names,
        "counts": {
            "footprints": len(footprints),
            "pads": len(pads),
            "tracks": len(tracks),
            "tracks_total_length_mm": round(sum(track_length_mm.values()), 6),
            "vias": len(vias),
            "zones": len(zones),
            "copper_filled_area_mm2": round(sum(z[2] for z in zones), 6),
        },
    }


def load_rev_board(rev: str, board_name: str, tmpdir: Path) -> Path:
    out = tmpdir / f"{rev.replace('/', '_')}_{board_name}"
    data = subprocess.run(
        ["git", "show", f"{rev}:{board_name}"], cwd=Path.cwd(), check=True, capture_output=True
    ).stdout
    out.write_bytes(data)
    return out


def diff_report(before: dict, after: dict, declared: set[str]) -> tuple[list[str], list[str]]:
    """返回 (非预期差异, 已声明的元数据改动)。"""
    problems: list[str] = []
    declared_changes: list[str] = []

    for key in ("footprints", "pads", "tracks", "vias", "zones", "nets"):
        b, a = before[key], after[key]
        if b == a:
            continue
        bs, as_ = collections.Counter(json.dumps(x, default=str) for x in b), collections.Counter(
            json.dumps(x, default=str) for x in a
        )
        removed = list((bs - as_).elements())
        added = list((as_ - bs).elements())
        problems.append(f"[{key}] 差异：改前 {len(b)} 项 / 改后 {len(a)} 项；删除 {len(removed)} / 新增 {len(added)}")
        for item in removed[:5]:
            problems.append(f"    - 改前独有: {item[:220]}")
        for item in added[:5]:
            problems.append(f"    + 改后独有: {item[:220]}")

    # 封装级元数据（不是几何，也不是连接）：属性位与 Value。
    # 任何改动都必须先在命令行用 --declare 显式声明，否则计为差异。
    for ref in sorted(set(before["footprint_meta"]) | set(after["footprint_meta"])):
        b = before["footprint_meta"].get(ref, {})
        a = after["footprint_meta"].get(ref, {})
        for field in ("attr", "value"):
            if b.get(field) == a.get(field):
                continue
            line = f"{ref}.{field}: {b.get(field)!r} → {a.get(field)!r}"
            if f"{ref}.{field}" in declared:
                declared_changes.append(line)
            else:
                problems.append(line)

    if before["track_length_mm"] != after["track_length_mm"]:
        problems.append("[track_length_mm] 逐层逐网络走线长度差异")
        keys = sorted(set(before["track_length_mm"]) | set(after["track_length_mm"]))
        for k in keys:
            b = before["track_length_mm"].get(k)
            a = after["track_length_mm"].get(k)
            if b != a:
                problems.append(f"    {k}: {b} -> {a} (Δ={(a or 0) - (b or 0):+.6f})")

    return problems, declared_changes


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--before")
    ap.add_argument("--before-rev")
    ap.add_argument("--after", required=True)
    ap.add_argument("--board-name", default="PCIe_to_M2.kicad_pcb")
    ap.add_argument("--dump-before")
    ap.add_argument("--dump-after")
    ap.add_argument(
        "--declare",
        action="append",
        default=[],
        help="显式声明允许的封装级元数据改动，形如 H3.attr（可重复）；未声明的改动一律计为差异",
    )
    args = ap.parse_args()

    after_path = Path(args.after).resolve()
    with tempfile.TemporaryDirectory() as td:
        tmpdir = Path(td)
        if args.before_rev:
            before_path = load_rev_board(args.before_rev, args.board_name, tmpdir)
        elif args.before:
            before_path = Path(args.before).resolve()
        else:
            ap.error("需要 --before 或 --before-rev")

        before = signature(before_path)
        after = signature(after_path)

    if args.dump_before:
        Path(args.dump_before).write_text(json.dumps(before, indent=1, default=str))
    if args.dump_after:
        Path(args.dump_after).write_text(json.dumps(after, indent=1, default=str))

    print(f"改前: {before['board']}")
    print(f"改后: {after['board']}")
    keys = ["footprints", "pads", "tracks", "tracks_total_length_mm", "vias", "zones", "copper_filled_area_mm2"]
    print(f"{'指标':<28} {'改前':>16} {'改后':>16} {'差值':>12}")
    for key in keys:
        b, a = before["counts"][key], after["counts"][key]
        delta = a - b
        print(f"{key:<28} {b:>16} {a:>16} {delta:>12}")
    print(f"{'网络数（短名）':<24} {len(before['nets']):>16} {len(after['nets']):>16} {len(after['nets']) - len(before['nets']):>12}")

    problems, declared_changes = diff_report(before, after, set(args.declare))
    print("\n几何与连接（要求逐项一致）：")
    for key in ("footprints", "pads", "tracks", "vias", "zones", "nets"):
        same = before[key] == after[key]
        print(f"  {'✔' if same else '✘'} {key}: {'逐项一致' if same else '存在差异'}")
    if declared_changes:
        print("\n已声明的元数据改动（非几何/连接，逐条列出以备复核）：")
        for line in declared_changes:
            print("  ·", line)
    if problems:
        print("\n检出非预期差异：")
        for line in problems:
            print("  " + line)
        print(f"\n结论：存在 {len(problems)} 项非预期差异。")
        return 1

    print("\n结论：几何与连接签名逐项一致，零漂移。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
