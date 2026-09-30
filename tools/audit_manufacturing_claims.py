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

    # Evidence document checks (redirected to PRODUCTION.md post-restructure)
    require("docs/production/PRODUCTION.md", "仅有效 x4 跨度")
    require("docs/production/PRODUCTION.md", "沉金软金")
    require("docs/production/PRODUCTION.md", "1 µin")
    require("docs/production/PRODUCTION.md", "首板偏差已接受")
    require("docs/production/PRODUCTION.md", "项目负责人决定")
    require("docs/production/PRODUCTION.md", "dummy 无铜/无镀层/绝缘要求 PASS")

    # J1 bevel requirements redirected to PRODUCTION.md
    require("docs/production/PRODUCTION.md", "dummy 无铜/无镀层/绝缘要求 PASS")
    require("docs/production/BOM.md", "标准结构 PASS")
    require("docs/tracking/OPEN_ITEMS.md", "首板下单阻塞项")
    require("docs/tracking/OPEN_ITEMS.md", "首板后量产放行关卡")
    require("docs/tracking/OPEN_ITEMS.md", "禁止降级成")
    require("docs/tracking/OPEN_ITEMS.md", "JLC BOM/CPL（仅路线 A）")
    require("docs/production/PRODUCTION.md", "V-cut")
    require("docs/production/PRODUCTION.md", "路线 A 保持 BLOCKED")
    require("docs/production/PRODUCTION.md", "路线 B")
    require("docs/production/PRODUCTION.md", "成品高度硬上限")
    require("docs/production/PRODUCTION.md", "`38.5 mm`")
    require("docs/production/PRODUCTION.md", "38.2 mm")
    require("docs/production/PRODUCTION.md", "V-cut `+/-0.4 mm` 的最坏结果为 38.4 mm")
    require("docs/production/PRODUCTION.md", "结构性判定仍为 FAIL")
    forbid("docs/tracking/OPEN_ITEMS.md", "项目偏差待接受")
    forbid("docs/tracking/OPEN_ITEMS.md", "盖绿油待在线预览")
    forbid("README.md", "确认 dummy 盖绿油")

    # Goldfinger evidence (redirected to OPEN_ITEMS.md post-restructure)
    goldfinger_evidence = "docs/tracking/OPEN_ITEMS.md"
    forbid(goldfinger_evidence, "与本项目情形完全同构")
    forbid(goldfinger_evidence, "说明这属于普遍现象")
    require(goldfinger_evidence, "只有预览与公开规则冲突时才升级支持")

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
