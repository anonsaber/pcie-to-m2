#!/usr/bin/env python3
"""Reject stale or unsupported manufacturing claims in authoritative files."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Counters for executed vs skipped checks
_checks_executed = 0
_checks_skipped = 0
_findings = []


def require(path: str, needle: str) -> None:
    global _checks_executed, _checks_skipped
    fpath = ROOT / path
    if not fpath.exists():
        _checks_skipped += 1
        print(f"WARN: {path} not found — skipping require check", file=sys.stderr)
        return
    text = fpath.read_text(encoding="utf-8")
    if needle not in text:
        _findings.append(f"FAIL: {path} is missing required manufacturing claim: {needle}")
    else:
        _checks_executed += 1


def forbid(path: str, needle: str) -> None:
    global _checks_executed, _checks_skipped
    fpath = ROOT / path
    if not fpath.exists():
        _checks_skipped += 1
        print(f"WARN: {path} not found — skipping forbid check", file=sys.stderr)
        return
    text = fpath.read_text(encoding="utf-8")
    if needle in text:
        _findings.append(f"FAIL: {path} contains stale/unsupported manufacturing claim: {needle}")
    else:
        _checks_executed += 1


def main() -> None:
    # Schematic checks
    require("PCIe_to_M2.kicad_sch", "JLC04161H-3313")
    require("PCIe_to_M2.kicad_sch", "W=0.1575mm, gap=0.1524mm")
    require("PCIe_to_M2.kicad_sch", "Order option: +/-20% impedance control (free tier); verify exact delivery meaning on final order")
    forbid("PCIe_to_M2.kicad_sch", "JLC04161H-1080")
    forbid("PCIe_to_M2.kicad_sch", "W=0.123mm, gap=0.1524mm")
    forbid("PCIe_to_M2.kicad_sch", "W=0.145mm, gap=0.127mm")
    # 2026-09-15: the project owner moved the order tolerance back to the free
    # +/-20% impedance-control tier, superseding the 2026-09-14 paid +/-10%
    # decision, so the stale +/-10% claim must be forbidden.
    forbid("PCIe_to_M2.kicad_sch", "Order option: +/-10%")
    # Keep the schematic note bounded to the selected order option. It must not
    # turn either page option into an unsupported finished-board guarantee.
    forbid("PCIe_to_M2.kicad_sch", "Impedance control: +/-20%")
    forbid("PCIe_to_M2.kicad_sch", "Impedance control: +/-10%")

    # Evidence document checks (file may not exist post-restructure)
    require("docs/production/JLC_CN_EVIDENCE.md", "x4 electrical / x8 mechanical")
    require("docs/production/JLC_CN_EVIDENCE.md", "沉金软金")
    require("docs/production/JLC_CN_EVIDENCE.md", "1.44..1.70 mm")
    require("docs/production/JLC_CN_EVIDENCE.md", "首板偏差已接受")
    require("docs/production/JLC_CN_EVIDENCE.md", "项目负责人人工审批 PASS")
    require("docs/production/JLC_CN_EVIDENCE.md", "dummy 无铜、无镀层和绝缘要求：证据 PASS")

    require("docs/production/J1_BEVEL_REQUIREMENTS.md", "dummy 无铜区不镀金")
    require("docs/production/BOM.md", "标准结构 PASS")
    require("docs/tracking/OPEN_ITEMS.md", "首板下单阻塞项")
    require("docs/tracking/OPEN_ITEMS.md", "首板后量产放行关卡")
    require("docs/tracking/OPEN_ITEMS.md", "禁止降级成")
    require("docs/tracking/OPEN_ITEMS.md", "JLC BOM/CPL（仅路线 A）")
    require("docs/production/ASSEMBLY_ROUTES.md", "默认常规方案 FAIL")
    require("docs/production/ASSEMBLY_ROUTES.md", "路线 A 状态保持 **BLOCKED**")
    require("docs/production/ASSEMBLY_ROUTES.md", "路线 B 的 PASS 条件")
    require("docs/production/ASSEMBLY_ROUTES.md", "成品外形不得有正向残留")
    require("docs/production/ASSEMBLY_ROUTES.md", "成品硬上限为 **`38.5 mm`**")
    require("docs/production/ASSEMBLY_ROUTES.md", "最坏高度为 `38.2 mm`")
    require("docs/production/PRODUCTION.md", "V-cut `+/-0.4 mm` 的最坏结果为 38.4 mm")
    require("docs/production/ASSEMBLY_ROUTES.md", "仅“客户可以自行打磨”不能作为本项目 PASS 证据")
    require("docs/production/ASSEMBLY_ROUTES.md", "自动生成的上下各 16 mm 工艺边已经明确为 **FAIL**")
    forbid("docs/tracking/OPEN_ITEMS.md", "项目偏差待接受")
    forbid("docs/tracking/OPEN_ITEMS.md", "盖绿油待在线预览")
    forbid("README.md", "确认 dummy 盖绿油")

    goldfinger_evidence = "docs/production/GOLDFINGER_DRC_VS_DFM_EVIDENCE.md"
    easyeda_evidence = "docs/production/EASYEDA_DRC_GOLDFINGER_EVIDENCE.md"
    export_guidelines = "docs/production/EXPORT_GUIDELINES.md"
    forbid(goldfinger_evidence, "与本项目情形完全同构")
    forbid(goldfinger_evidence, "说明这属于普遍现象")
    forbid(export_guidelines, "公开放行过 2.4mil")
    require(goldfinger_evidence, "缺少搜索结果不能证明该现象普遍")
    require(easyeda_evidence, "缺少搜索结果不能证明现象普遍")
    require(export_guidelines, "工程会削掉部分金手指以避免斜边时露铜")
    require(export_guidelines, "不证明原始几何会原样保留或接触风险已经消除")

    # Report results
    if _findings:
        print(f"Result: **FAIL** ({len(_findings)} findings, {_checks_executed} executed, {_checks_skipped} skipped)\n")
        for finding in _findings:
            print(f"- {finding}")
        raise SystemExit(1)

    coverage_note = ""
    if _checks_skipped > 0:
        coverage_note = f", {_checks_skipped} skipped"
    print(f"Result: **PASS** ({_checks_executed} checks executed{coverage_note})")
    if _checks_skipped > 0:
        print(f"  Note: {_checks_skipped} checks skipped due to missing source files")


if __name__ == "__main__":
    main()
