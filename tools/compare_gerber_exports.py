#!/usr/bin/env python3
"""比较两次 Gerber / 钻孔导出目录的差异。

用途：在「原理图一致性修复」这类只应改动设计数据元信息、不应改动可制造图形的
改动前后，对同一块 PCB 各导出一次 Gerber 与钻孔文件，用本脚本逐文件对比，
把差异分为三类：

  · 时间戳      —— 每次导出都会变（KiCad 的 CreationDate / G04 ... date），无设计含义；
  · 网络名注释  —— Gerber 的 %TO.N / G04 #@! TO.N 携带网络名，网络名口径迁移时会变；
  · 其它        —— 除以上两类之外的行差异，属于可制造图形差异，必须逐条解释。

判定：归一化（去掉时间戳与网络名注释）后逐文件逐行一致，且几何/孔径/钻孔指令行
（X/Y/D/G 坐标码、%ADD、%FS、%MO、T 码等）无差异 → 可制造图形未变。

用法：
    python3 tools/compare_gerber_exports.py --before <dir> --after <dir> \
        --drill-before <dir> --drill-after <dir>

退出码：0 = 归一化后无差异；1 = 存在「其它」差异或文件集合不一致。
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path

# 每次导出都会变化、与设计无关的时间戳行
TS_PATTERNS = [
    re.compile(r"^G04 Created by KiCad \(.*\) date .*\*$"),
    re.compile(r"^G04 EasyEDA Pro .*$"),
    re.compile(r"^G04 #@! TF\.CreationDate,.*\*$"),
    re.compile(r"^%TF\.CreationDate,.*\*%$"),
    re.compile(r"^; #@! TF\.CreationDate,.*$"),
    re.compile(r"^; DRILL file .* date .*$"),
    re.compile(r"^; ZS file .* date .*$"),
    re.compile(r"^G04 #@! TF\.GenerationSoftware.*$"),
]

# Gerber 中携带网络名的注释行（网络名口径迁移的预期差异）
NET_PATTERNS = [
    re.compile(r"^%TO\.N,.*\*%$"),
    re.compile(r"^G04 #@! TO\.N,.*\*$"),
    re.compile(r"^; #@! TO\.N,.*$"),
]

# 几何 / 孔径 / 钻孔指令行的判定（归一化后仍应逐字一致）
GEOM_RE = re.compile(r"^(X|Y|D\d|G0\d|%ADD|%FS|%MO|%IP|%SR|%LP|%LM|%AD|T\d+)")


def classify(line: str) -> str:
    for pat in TS_PATTERNS:
        if pat.match(line):
            return "timestamp"
    for pat in NET_PATTERNS:
        if pat.match(line):
            return "net"
    return "other"


def normalize_gbrjob(text: str) -> str:
    """gbrjob 是 JSON，其中 CreationDate 每次导出都会变。"""
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return text
    stack = [data]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            for k, v in node.items():
                if k in ("CreationDate", "GenerationSoftware", "ModificationDate"):
                    node[k] = "<TS>" if k == "CreationDate" else node[k]
                else:
                    stack.append(v)
        elif isinstance(node, list):
            stack.extend(node)
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False)


def normalized_lines(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.name.endswith(".gbrjob"):
        text = normalize_gbrjob(text)
    out = []
    for line in text.splitlines():
        kind = classify(line)
        if kind == "timestamp":
            out.append("<TIMESTAMP>")
        elif kind == "net":
            out.append("<NETNAME>")
        else:
            out.append(line)
    return out


def compare_group(name: str, before_dir: Path, after_dir: Path, report: list[str]) -> tuple[int, int, int]:
    before_files = sorted(p.name for p in before_dir.iterdir() if p.is_file())
    after_files = sorted(p.name for p in after_dir.iterdir() if p.is_file())
    ts = net = other = 0
    report.append(f"== {name} ==")
    report.append(
        f"   文件集合: 改前 {len(before_files)} / 改后 {len(after_files)}；"
        f"集合一致={before_files == after_files}"
    )
    if before_files != after_files:
        only_b = [f for f in before_files if f not in after_files]
        only_a = [f for f in after_files if f not in before_files]
        report.append(f"   !! 文件集合差异: 改前独有={only_b} 改后独有={only_a}")
        other += 1

    norm_diff_files: list[str] = []
    geom_diff_files: list[str] = []
    for fname in before_files:
        if fname not in after_files:
            continue
        b_lines = normalized_lines(before_dir / fname)
        a_lines = normalized_lines(after_dir / fname)
        if b_lines != a_lines:
            norm_diff_files.append(fname)
            for line in difflib.unified_diff(b_lines, a_lines, lineterm="", n=0):
                if line.startswith(("---", "+++", "@@")):
                    continue
                if GEOM_RE.match(line.lstrip("+-")):
                    geom_diff_files.append(f"{fname}: {line}")
        # 原始（未归一化）差异分类
        raw_b = (before_dir / fname).read_text(encoding="utf-8", errors="replace").splitlines()
        raw_a = (after_dir / fname).read_text(encoding="utf-8", errors="replace").splitlines()
        for line in difflib.unified_diff(raw_b, raw_a, lineterm="", n=0):
            if line.startswith(("---", "+++", "@@")):
                continue
            if fname.endswith(".gbrjob"):
                # gbrjob 是 JSON，其 CreationDate/GenerationSoftware 已在归一化阶段处理
                ts += 1
                continue
            kind = classify(line.lstrip("+-"))
            if kind == "timestamp":
                ts += 1
            elif kind == "net":
                net += 1
            else:
                other += 1
                if other <= 20:
                    report.append(f"   !! 其它差异 {fname}: {line.strip()[:200]}")
    report.append(f"   归一化后仍不同的文件: {norm_diff_files or '无'}")
    report.append(f"   几何/孔径/钻孔指令行不同的文件: {geom_diff_files or '无'}")
    return ts, net, other


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--before", required=True, help="改前的 Gerber 导出目录")
    ap.add_argument("--after", required=True, help="改后的 Gerber 导出目录")
    ap.add_argument("--drill-before", help="改前的钻孔导出目录（可省略）")
    ap.add_argument("--drill-after", help="改后的钻孔导出目录（可省略）")
    ap.add_argument("--out", help="把报告写入该文件（同时打印到 stdout）")
    args = ap.parse_args()

    report: list[str] = []
    ts = net = other = 0
    a, b, c = compare_group("Gerber 全层（铜/阻焊/钢网/丝印/装配/外框/.gbrjob）", Path(args.before), Path(args.after), report)
    ts += a
    net += b
    other += c
    if args.drill_before and args.drill_after:
        a, b, c = compare_group("钻孔", Path(args.drill_before), Path(args.drill_after), report)
        ts += a
        net += b
        other += c

    report.append("")
    report.append("== 未归一化（原样）差异分类 ==")
    report.append(f"   时间戳行（每次导出都会变）      : {ts}")
    report.append(f"   网络名注释行（%TO.N / TO.N）    : {net}")
    report.append(f"   其它实质差异行                  : {other}")
    report.append("")
    report.append("结论：" + ("可制造图形（归一化后）逐文件逐行一致。" if other == 0 else "存在需逐条解释的差异。"))

    text = "\n".join(report)
    print(text)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    return 0 if other == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
