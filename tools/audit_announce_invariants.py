#!/usr/bin/env python3
"""Announce-pack invariant gate.

口径（announce/README.md + 项目业主 2026-09-30）：
    声明正文只写**要求与期望**，不写实施记录。判定标准是**类别**，不是真假：
    即便料号与余量数字都正确，也不得进入声明正文。

五条检查（任一命中即 FAIL，逐个列出命中位置）：
  1. MODEL     —— 料号 / 型号 / 厂商词
  2. QUANTITY  —— 量级词，**白名单制**，仅允许 {3.3 V, 12 V, 3 A}
  3. CLOSURE   —— 闭合 / 完成状态词
  4. REF       —— 内部文件引用（docs/ tools/ 路径、commit 哈希、非同级的 .md 链接）
  5. DATESTAMP —— ISO 日期戳（声明不应记录「何时发生」）

FAIL-CLOSED：不做降级、不做豁免；缺目录 / 空包 / 任何异常一律 exit=1。
不依赖 KiCad，纯 stdlib。
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "announce"

# ---------------------------------------------------------------- 1. 料号/型号
MODEL_PATTERNS = [
    r"\bC\d{7}\b",          # LCSC 料号 C3002639
    r"\bLCED\d*\b",         # LCSC LCED 料号
    r"\bCKST\d+\b",         # 屏蔽电感系列号
    r"\bCKD\d+\b",
    r"\bRT\d{4}A?\b",       # 电源 IC 型号 RT8296A
    r"\bMP[0-9]{2,4}[A-Z]?\b",
    r"\bCENKER\b",
    r"\bLCSC\b",
]
MODEL_RE = re.compile("|".join(f"(?:{p})" for p in MODEL_PATTERNS), re.IGNORECASE)

# --------------------------------------------------------- 2. 量级词（白名单）
UNIT_RE = re.compile(
    r"([0-9]+(?:\.[0-9]+)?)\s?"
    r"(V|A|W|Hz|kHz|MHz|GHz|mm|°C|°F|µH|uH|mH|µm|µF|nF|pF|mA|µA|uA|ps|ns|µs|ms|"
    r"Ω|kΩ|MΩ|mm²|m²)"
)
# 目标量级：声明唯一允许出现的数值。新增任何数值都会在此 FAIL 并指明具体 token。
ALLOWED_QUANTITIES = {("3.3", "V"), ("12", "V"), ("3", "A")}

# ------------------------------------------------------------ 3. 闭合状态词
CLOSURE_RE = re.compile(
    r"已闭合|已修复|已整改|已解决|已验证|已通过|已上线|已放行|已完成|已落地|"
    r"已收敛|已消除|已清零|符合预期|满足要求|已满足",
    re.IGNORECASE,
)

# ---------------------------------------------------------- 4. 内部文件引用
# 注意：不匹配「裸十六进制串」。LCSC 料号（如 C3002639）本身就是 8 位十六进制，
# 裸 hash 匹配会把料号误报成 commit。故 commit 引用必须有显式上下文。
REF_RE = re.compile(
    r"(?<![\w./-])(?:docs|tools|data|scripts|lib|libs|gerbers?)/[^\s)`'\"，。、）]+"
    r"|[`\"](?:docs|tools|data|scripts)/[^`\"]+[`\"]"
    r"|\b(?:commit|提交)\s*[`「\"]?[0-9a-f]{7,40}[`」\"]?"
    r"|[`「\"](?i:[0-9a-f]{7,40})[`」\"]"
)
# 同级声明文件链接是包内结构，不算「内部文件引用」
SIBLING_MD_RE = re.compile(r"\(\s*0[0-9]-[a-z0-9_-]+\.md\s*\)")

# ---------------------------------------------------------- 5. 日期戳
DATESTAMP_RE = re.compile(r"\b20\d{2}-\d{2}-\d{2}\b")


def scan(path: Path) -> list[str]:
    """返回该文件的全部违规项，每项一行 'file:line: 类别 —— 命中内容'。"""
    text = path.read_text(encoding="utf-8")
    hits: list[str] = []

    for lineno, line in enumerate(text.splitlines(), 1):
        for m in MODEL_RE.finditer(line):
            hits.append(f"{path.name}:{lineno}: 1-料号/型号 —— {m.group(0)}")

        for num, unit in UNIT_RE.findall(line):
            if (num, unit) not in ALLOWED_QUANTITIES:
                hits.append(
                    f"{path.name}:{lineno}: 2-量级词越界 —— {num} {unit}"
                    f"（白名单仅 {sorted(ALLOWED_QUANTITIES)}）"
                )

        for m in CLOSURE_RE.finditer(line):
            hits.append(f"{path.name}:{lineno}: 3-闭合状态词 —— {m.group(0)}")

        stripped = SIBLING_MD_RE.sub(" ", line)
        for m in REF_RE.finditer(stripped):
            hits.append(f"{path.name}:{lineno}: 4-内部文件引用 —— {m.group(0)}")

        for m in DATESTAMP_RE.finditer(line):
            hits.append(f"{path.name}:{lineno}: 5-日期戳 —— {m.group(0)}")

    return hits


def main() -> int:
    if not PACK.is_dir():
        print(f"Result: **FAIL** —— 声明包目录不存在：{PACK}", file=sys.stderr)
        return 1

    files = sorted(PACK.glob("*.md"))
    if not files:
        print(f"Result: **FAIL** —— 声明包为空：{PACK}", file=sys.stderr)
        return 1

    print(f"# Announce Invariant Audit（{len(files)} 份声明）")
    print(f"声明包：{PACK.relative_to(ROOT)}")
    print(f"允许量级（白名单）：{sorted(ALLOWED_QUANTITIES)}")
    print("检查项：1 料号/型号 · 2 量级词越界 · 3 闭合状态词 · "
          "4 内部文件引用 · 5 日期戳\n")

    all_hits = [h for f in files for h in scan(f)]

    if all_hits:
        print(f"Result: **FAIL**（{len(all_hits)} 项命中，扫描 {len(files)} 份）\n")
        for h in all_hits:
            print(f"- {h}")
        print("\n口径：声明只写要求与期望，实施记录一律不进正文"
              "（哪怕是已验证的正确结论）。")
        return 1

    print(f"Result: **PASS**（{len(files)} 份声明，0 命中）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
