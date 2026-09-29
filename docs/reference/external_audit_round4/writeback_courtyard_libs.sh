#!/usr/bin/env bash
# 整改⑪：把与板内一致的 courtyard 回写到本仓自有库（仅本地库）。
#
# 口径与 apply_courtyard_final.sh 完全一致（按封装名索引）：
#   H3 / H4 & H5 / J1 : 本体 ∪ 焊盘，外扩 0.25mm
#   U1                : 本体 ∪ 焊盘，外扩 0.10mm（高密度区）
#   L1                : 本体 ∪ 焊盘，外扩 0.00mm（与 CSS1 本体相交，见 RESULT 文档）
#
# 系统库 /usr/share/kicad/** 严禁改动：18 个通用阻容/LED 的封装源库为系统库，
# 不进本仓，故无回写；板内 courtyard 一旦落盘即固化在 .kicad_pcb 上，不受系统库更新影响。
#
# 用法： bash writeback_courtyard_libs.sh <repo_root>
set -euo pipefail
ROOT="${1:?repo root}"
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LIB="$DIR/apply_courtyard.py"

run() {  # run <file> <extra args...>
  local f="$1"; shift
  python3 "$LIB" "$f" -o "$f" --key-by name "$@"
}

# --- Custom.pretty ---
run "$ROOT/libraries/Custom.pretty/M2_2260_standoff_GND_H3.kicad_mod" \
    --default-caliber union --default-margin 0.25
run "$ROOT/libraries/Custom.pretty/M3_NPTH_3.4mm.kicad_mod" \
    --default-caliber union --default-margin 0.25

# --- Production.pretty ---
run "$ROOT/libraries/Production.pretty/PCIe_x8_mech_x4_active_edge_candidate.kicad_mod" \
    --default-caliber union --default-margin 0.25
run "$ROOT/libraries/Production.pretty/RT8296AHZSP_SOP8_EP_Option1_JLC_C259730.kicad_mod" \
    --replace --default-caliber union --default-margin 0.10
run "$ROOT/libraries/Production.pretty/L_CKST0603_7p4x6p6_JLC_C3002639.kicad_mod" \
    --replace --default-caliber union --default-margin 0.00
