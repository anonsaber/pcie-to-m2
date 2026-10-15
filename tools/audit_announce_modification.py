#!/usr/bin/env python3
"""announce 内容修改管控门禁（两次人工确认约束的机器侧执行）。

口径（announce/README.md 修改管控条目 + AGENTS.md §6.7）：
    本包内任何声明的内容修改，必须经过两次独立人工确认后方可
    合入；未获两次人工确认的修改一律不得进入本包。

门禁的诚实边界：
    本脚本只验证「声明正文与已批准基线一致」，**不验证**是否真有
    两次人工确认——后者属于提交评审环节的责任，机器无法替代。
    本门禁的作用是迫使任何声明内容修改显式同步基线，使修改留下
    可追溯痕迹；未同步基线的修改一律失败。

检查（fail-closed，任一命中即 exit=1）：
  1. 基线文件缺失 / 无法解析
  2. announce/ 目录缺失 / 为空
  3. 声明文件内容哈希与基线不一致（新增、删除、修改均命中）
  4. 基线记录了 announce/ 中不存在的文件（悬空条目）

基线更新（仅限两次人工确认通过后执行）：
    python3 -c "import hashlib,json,Pathlib"  # 见 tools/update_announce_baseline.py
    或直接复算：对 announce/*.md 逐文件取 sha256 写入基线。

不依赖 KiCad，纯 stdlib。
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "announce"
BASELINE = ROOT / "tools" / "announce_baseline.json"


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    # 1. fail-closed：基线必须存在且可解析
    if not BASELINE.is_file():
        print(f"Result: **FAIL** —— 基线文件缺失：{BASELINE.relative_to(ROOT)}", file=sys.stderr)
        return 1
    try:
        data = json.loads(BASELINE.read_text(encoding="utf-8"))
        expected: dict[str, str] = data["files"]
        if not isinstance(expected, dict) or not expected:
            raise ValueError("files 字段缺失或为空")
    except Exception as exc:  # noqa: BLE001 —— 任何解析异常一律 fail-closed
        print(f"Result: **FAIL** —— 基线文件无法解析：{exc}", file=sys.stderr)
        return 1

    # 2. fail-closed：声明包必须存在且非空
    if not PACK.is_dir():
        print(f"Result: **FAIL** —— 声明包目录不存在：{PACK}", file=sys.stderr)
        return 1
    files = sorted(PACK.glob("*.md"))
    if not files:
        print(f"Result: **FAIL** —— 声明包为空：{PACK}", file=sys.stderr)
        return 1

    print("# Announce Modification Audit（两次人工确认约束 · 基线一致性）")
    print(f"声明包：{PACK.relative_to(ROOT)}")
    print(f"基线：{BASELINE.relative_to(ROOT)}（{len(expected)} 条记录）")
    print("边界：仅验证内容与已批准基线一致；两次人工确认属提交评审环节，门禁不替代。\n")

    actual = {f.name: sha256_of(f) for f in files}
    hits: list[str] = []

    # 3. 内容不一致（含新增）
    for name, h in actual.items():
        if name not in expected:
            hits.append(f"{name}: 新增声明未在基线中（需两次人工确认后更新基线）")
        elif expected[name] != h:
            hits.append(
                f"{name}: 内容与基线不一致"
                f"（基线 {expected[name][:12]}… != 实际 {h[:12]}…）"
            )

    # 4. 悬空条目（基线记录了已删除的文件）
    for name in expected:
        if name not in actual:
            hits.append(f"{name}: 基线记录但 announce/ 中不存在（悬空条目）")

    if hits:
        print(f"Result: **FAIL**（{len(hits)} 项命中，扫描 {len(files)} 份）\n")
        for h in hits:
            print(f"- {h}")
        print("\n口径：声明内容修改必须经过两次独立人工确认后方可合入；"
              "确认通过后须同步更新基线，否则本门禁失败。")
        return 1

    print(f"Result: **PASS**（{len(files)} 份声明，0 项命中，与基线一致）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
