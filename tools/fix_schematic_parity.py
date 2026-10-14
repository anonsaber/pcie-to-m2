#!/usr/bin/env python3
"""整改⑨：消除 kicad-cli 原理图一致性（schematic parity）告警。

修复四类 parity 项，全部采用 KiCad 标准做法（等价于「从原理图更新 PCB」+ 属性规范化），
不使用任何抑制/降级手段：

  1) extra_footprint（仅 PCB 存在的封装 H3–H7）
        → 打上 `board_only`（"不在原理图中"）并统一「排除 BOM / 排除坐标文件」。
        ⚠ 必须先于任何「从原理图更新 PCB」执行，否则这些封装会被当作多余封装删除。

  2) footprint_symbol_field_mismatch（21 项缺 JLCPCB + J1 Datasheet 不同）
        → 以原理图网表为准，把符号字段（Value / Datasheet / 自定义字段）同步到 PCB 封装。
          （标准流程「从原理图更新 PCB」的字段更新步骤）

  3) net_conflict（141 项：PCB 网络名缺根图纸层级前缀）
        → 把 PCB 网络名统一为原理图网表给出的规范名（根图纸路径前缀 "/"），
          并同步 .kicad_pro 的 netclass_patterns，使网络类归属保持不变。

  4) footprint_symbol_mismatch（J1 Value + 排除 BOM 属性）
        → 在**原理图侧**对齐：J1 是 PCB 自身的金手指（非采购件），
          按 EXPORT_GUIDELINES「以 PCB 最终实物为准」把符号 Value 对齐为封装名，
          并把符号标为「排除 BOM」。判定依据见本脚本 README 段落与整改报告。

脚本是幂等的：已修复的项再次运行不会再产生改动。

用法：
    python3 tools/fix_schematic_parity.py            # 只打印将发生的改动（dry-run）
    python3 tools/fix_schematic_parity.py --apply    # 落盘
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

from kicad_runtime import kicad_cli

ROOT_PREFIX = "/"

# J1 判定依据：PCB 金手指属于 PCB 自身结构，不是采购件 → 原理图侧排除 BOM；
# Value 以 PCB 最终实物（封装名 PCIe_x8_mech_x4_active_edge_candidate）为准。
J1_REF = "J1"
J1_VALUE = "PCIe_x8_mech_x4_active_edge"

PROPERTY_TEMPLATE = """\t\t(property "{name}" "{value}"
\t\t\t(at 0 0 0)
\t\t\t(layer "F.Fab")
\t\t\t(hide yes)
\t\t\t(uuid "{uid}")
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)"""


# --------------------------------------------------------------------------- #
# 基础工具
# --------------------------------------------------------------------------- #
def sexpr_blocks(text: str, marker: str) -> list[tuple[int, int]]:
    """返回 text 中所有以 marker 开头（行首缩进处）的括号平衡块 [start, end)。"""
    spans: list[tuple[int, int]] = []
    pos = 0
    while True:
        idx = text.find(marker, pos)
        if idx < 0:
            return spans
        depth = 0
        for k in range(idx, len(text)):
            if text[k] == "(":
                depth += 1
            elif text[k] == ")":
                depth -= 1
                if depth == 0:
                    spans.append((idx, k + 1))
                    pos = k + 1
                    break
        else:
            raise ValueError(f"括号不平衡，marker={marker!r} @ {idx}")


def property_span(block: str, name: str) -> tuple[int, int] | None:
    """返回块内 (property "name" ...) 的跨度。"""
    for start, end in sexpr_blocks(block, f'(property "{name}"'):
        return start, end
    return None


def insert_after_last_property(block: str, addition: str) -> str:
    """把 addition 插到最后一条属性之后（KiCad 会把自定义字段排在内建字段之后）。"""
    spans = sexpr_blocks(block, "(property ")
    if not spans:
        raise ValueError("封装块内没有任何属性，无法确定插入点")
    at = spans[-1][1]
    return block[:at] + "\n" + addition + block[at:]


def set_property(block: str, name: str, value: str, changes: list[str], ref: str) -> str:
    span = property_span(block, name)
    if span:
        start, end = span
        seg = block[start:end]
        old = re.match(r'\(property "' + re.escape(name) + r'" "([^"]*)"', seg).group(1)
        if old == value:
            return block
        changes.append(f"{ref}: 属性 {name}: {old!r} → {value!r}")
        head = re.match(r'\(property "' + re.escape(name) + r'" "[^"]*"', seg).end()
        new_seg = f'(property "{name}" "{value}"' + seg[head:]
        return block[:start] + new_seg + block[end:]
    addition = PROPERTY_TEMPLATE.format(name=name, value=value, uid=uuid.uuid4())
    changes.append(f"{ref}: 新增属性 {name} = {value!r}")
    return insert_after_last_property(block, addition)


ATTR_ORDER = ["through_hole", "smd", "board_only", "exclude_from_pos_files", "exclude_from_bom"]


def set_attrs(block: str, add: set[str], remove: set[str], changes: list[str], ref: str) -> str:
    m = re.search(r"\n\t\t\(attr ([^)]*)\)", block)
    current = set(m.group(1).split()) if m else set()
    want = (current - remove) | add
    want_str = " ".join(k for k in ATTR_ORDER if k in want)
    if want_str == " ".join(k for k in ATTR_ORDER if k in current):
        return block
    changes.append(f"{ref}: 属性位 {sorted(current) or '（无）'} → {want_str.split()}")
    if m:
        return block[: m.start()] + f"\n\t\t(attr {want_str})" + block[m.end() :]
    return insert_after_last_property(block, f"\t\t(attr {want_str})")


# --------------------------------------------------------------------------- #
# 主流程
# --------------------------------------------------------------------------- #
def parse_schematic_flags(sch_text: str) -> dict[str, dict]:
    """从原理图取每个符号实例的 in_bom / dnp / on_board（网表 XML 不导出这些位）。"""
    flags: dict[str, dict] = {}
    for start, end in sexpr_blocks(sch_text, "\n  (symbol "):
        block = sch_text[start:end]
        ref = re.search(r'\(property "Reference" "([^"]*)"', block)
        if not ref:
            continue
        entry = {}
        for key in ("in_bom", "dnp", "on_board"):
            m = re.search(r"\(" + key + r" (yes|no)\)", block)
            entry[key] = (m.group(1) == "yes") if m else True
        flags[ref.group(1)] = entry
    return flags


def export_netlist(sch: Path, out: Path) -> None:
    subprocess.run(
        [str(kicad_cli()), "sch", "export", "netlist", "--format", "kicadxml", "-o", str(out), str(sch)],
        check=True,
        capture_output=True,
    )


def parse_netlist(path: Path) -> tuple[dict, list[str]]:
    root = ET.parse(path).getroot()
    comps: dict[str, dict] = {}
    for comp in root.find("components"):
        fields = {}
        for field in comp.find("fields") if comp.find("fields") is not None else []:
            fields[field.attrib["name"]] = field.text or ""
        comps[comp.attrib["ref"]] = {
            "value": comp.findtext("value") or "",
            "datasheet": comp.findtext("datasheet") or "",
            "in_bom": comp.attrib.get("in_bom", "yes") == "yes",
            "on_board": comp.attrib.get("on_board", "yes") == "yes",
            "fields": fields,
        }
    nets = [n.attrib["name"] for n in root.find("nets")]
    return comps, nets


def fix_pcb(pcb_text: str, comps: dict, net_names: list[str]) -> tuple[str, list[str]]:
    changes: list[str] = []
    netlist_nets = {n for n in net_names if not n.startswith("unconnected-")}
    short_to_full = {n.lstrip(ROOT_PREFIX): n for n in netlist_nets}

    # ---- 1) 属性 + 2) 字段 -------------------------------------------------
    spans = sexpr_blocks(pcb_text, "\t(footprint ")
    out = []
    prev = 0
    for start, end in spans:
        out.append(pcb_text[prev:start])
        block = pcb_text[start:end]
        ref_match = re.search(r'\(property "Reference" "([^"]*)"', block)
        ref = ref_match.group(1) if ref_match else ""
        sym = comps.get(ref)

        if sym is None:
            # 仅 PCB 存在的封装（安装孔 / 定位孔）→ board_only + 排除 BOM/坐标
            block = set_attrs(
                block,
                {"board_only", "exclude_from_pos_files", "exclude_from_bom"},
                set(),
                changes,
                ref,
            )
        else:
            block = set_property(block, "Value", sym["value"], changes, ref)
            block = set_property(block, "Datasheet", sym["datasheet"], changes, ref)
            for name, value in sym["fields"].items():
                if name in ("Footprint", "Datasheet", "Description"):
                    continue
                block = set_property(block, name, value, changes, ref)
            add = set()
            remove = set()
            if not sym["in_bom"]:
                add.add("exclude_from_bom")
            else:
                remove.add("exclude_from_bom")
            block = set_attrs(block, add, remove, changes, ref)
        out.append(block)
        prev = end
    out.append(pcb_text[prev:])
    pcb_text = "".join(out)

    # ---- 3) 网络名口径 -----------------------------------------------------
    def rename(match: re.Match) -> str:
        name = match.group(1)
        full = short_to_full.get(name)
        if full and full != name:
            return f'(net "{full}")'
        return match.group(0)

    renamed = re.sub(r'\(net "([^"]*)"\)', rename, pcb_text)
    old_refs = re.findall(r'\(net "([^"]*)"\)', pcb_text)
    new_refs = re.findall(r'\(net "([^"]*)"\)', renamed)
    really = sum(1 for a, b in zip(old_refs, new_refs) if a != b)
    changes.append(f"PCB: {really} 处网络引用由「短名」改写为原理图网表规范名（前缀 {ROOT_PREFIX!r}）")
    return renamed, changes


def fix_project(pro_text: str, net_names: list[str]) -> tuple[str, list[str]]:
    changes = []
    netlist_nets = {n for n in net_names if not n.startswith("unconnected-")}

    def repl(match: re.Match) -> str:
        pattern = match.group(1)
        if pattern.startswith(ROOT_PREFIX):
            return match.group(0)
        if any(n.startswith(ROOT_PREFIX) and n[len(ROOT_PREFIX) :].startswith(pattern.rstrip("*")) for n in netlist_nets):
            changes.append(f"netclass_patterns: {pattern!r} → {ROOT_PREFIX + pattern!r}")
            return f'"pattern": "{ROOT_PREFIX}{pattern}"'
        return match.group(0)

    return re.sub(r'"pattern": "([^"]*)"', repl, pro_text), changes


def extract_pcb_descriptions(pcb_text: str) -> dict[str, str]:
    """PCB 封装上人工撰写的 Description（制造/选型信息），用于回填到原理图符号。"""
    out: dict[str, str] = {}
    for start, end in sexpr_blocks(pcb_text, "\t(footprint "):
        block = pcb_text[start:end]
        ref = re.search(r'\(property "Reference" "([^"]*)"', block)
        span = property_span(block, "Description")
        if ref and span:
            value = re.match(r'\(property "Description" "([^"]*)"', block[span[0] : span[1]])
            if value and value.group(1):
                out[ref.group(1)] = value.group(1)
    return out


def fix_schematic(sch_text: str, fp_descriptions: dict[str, str], changes: list[str]) -> str:
    # 1) J1：Value 以 PCB 最终实物为准；PCB 金手指是板体结构、非采购件 → 排除 BOM
    m = re.search(r'\(property "Reference" "' + J1_REF + r'"', sch_text)
    if not m:
        raise ValueError("原理图中找不到 J1")
    for start, end in sexpr_blocks(sch_text, "\n  (symbol "):
        if not (start <= m.start() < end):
            continue
        block = sch_text[start:end]
        new_block, n = re.subn(r"\(in_bom yes\)", "(in_bom no)", block, count=1)
        if n:
            changes.append(f"原理图 {J1_REF}: in_bom yes → no（PCB 金手指为板体结构，非采购件）")
        if f'(property "Value" "{J1_VALUE}"' not in new_block:
            new_block, n = re.subn(
                r'\(property "Value" "[^"]*"', f'(property "Value" "{J1_VALUE}"', new_block, count=1
            )
            if n:
                changes.append(f'原理图 {J1_REF}: Value → "{J1_VALUE}"（以 PCB 最终实物为准）')
        sch_text = sch_text[:start] + new_block + sch_text[end:]
        break

    # 2) 封装的 Description（制造信息）回填到对应符号，避免在两侧之间丢失信息
    for start, end in reversed(sexpr_blocks(sch_text, "\n  (symbol ")):
        block = sch_text[start:end]
        ref_match = re.search(r'\(property "Reference" "([^"]*)"', block)
        if not ref_match:
            continue
        ref = ref_match.group(1)
        if ref not in fp_descriptions:
            continue
        value = fp_descriptions[ref]
        span = property_span(block, "Description")
        if span:
            old = re.match(r'\(property "Description" "([^"]*)"', block[span[0] : span[1]]).group(1)
            if old == value:
                continue
            head = re.match(r'\(property "Description" "[^"]*"', block[span[0] : span[1]]).end()
            new_block = (
                block[: span[0]]
                + f'(property "Description" "{value}"'
                + block[span[0] + head : span[1]]
                + block[span[1] :]
            )
        else:
            at = re.search(r"\(at ([-\d.]+) ([-\d.]+) ?\d*\)", block)
            x, y = (at.group(1), at.group(2)) if at else ("0", "0")
            span_props = sexpr_blocks(block, "(property ")
            if not span_props:
                continue
            prop_end = span_props[-1][1]
            addition = (
                f'\n    (property "Description" "{value}" (at {x} {y} 0)'
                f" (effects (font (size 1.27 1.27)) (hide yes)))"
            )
            new_block = block[:prop_end] + addition + block[prop_end:]
        changes.append(f"原理图 {ref}: 回填 Description（与 PCB 封装一致，信息不丢失）")
        sch_text = sch_text[:start] + new_block + sch_text[end:]
    return sch_text


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project-dir", default=".")
    ap.add_argument("--apply", action="store_true", help="落盘（默认 dry-run）")
    args = ap.parse_args()

    base = Path(args.project_dir).resolve()
    pcb_path = base / "PCIe_to_M2.kicad_pcb"
    pro_path = base / "PCIe_to_M2.kicad_pro"
    sch_path = base / "PCIe_to_M2.kicad_sch"

    # 原理图是网络名与字段的权威来源：先改原理图，再由修改后的原理图导出网表，
    # 最后用该网表同步 PCB（顺序与「先设属性、再从原理图更新 PCB」的要求一致）。
    pcb_before = pcb_path.read_text()
    fp_descriptions = extract_pcb_descriptions(pcb_before)

    sch_changes: list[str] = []
    sch_fixed = fix_schematic(sch_path.read_text(), fp_descriptions, sch_changes)

    with tempfile.TemporaryDirectory() as td:
        netlist = Path(td) / "netlist.xml"
        staged_sch = Path(td) / sch_path.name
        staged_sch.write_text(sch_fixed)
        export_netlist(staged_sch, netlist)
        comps, nets = parse_netlist(netlist)
        for ref, flag in parse_schematic_flags(sch_fixed).items():
            if ref in comps:
                comps[ref].update(flag)

    pcb_fixed, pcb_changes = fix_pcb(pcb_before, comps, nets)
    pro_fixed, pro_changes = fix_project(pro_path.read_text(), nets)

    all_changes = sch_changes + pcb_changes + pro_changes
    results = {pcb_path: pcb_fixed, pro_path: pro_fixed, sch_path: sch_fixed}

    if not all_changes:
        print("无需改动：parity 相关项已全部处于期望状态。")
        return 0

    for line in all_changes:
        print("  •", line)

    if args.apply:
        for path, text in results.items():
            path.write_text(text)
        print(f"\n已写入 {len(results)} 个文件。")
    else:
        print("\n（dry-run，未写入；加 --apply 落盘）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
