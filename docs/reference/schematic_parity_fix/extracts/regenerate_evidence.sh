#!/usr/bin/env bash
# 重新生成「整改⑨：原理图一致性修复」的全部验收证据。
#
# 用法：
#   bash docs/reference/schematic_parity_fix/extracts/regenerate_evidence.sh [基线 revision]
#
# 基线默认 4861609（本项动工时的 origin/main）。所有「改前」样本都从该 revision 的
# 只读快照（git archive 到临时目录）导出，确保基线可复现、不受工作区脏文件影响。
#
# 产出：与本脚本同目录的 7 个 .txt 证据文件。
set -euo pipefail

REPO_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)
cd "$REPO_ROOT"
BASELINE="${1:-4861609}"
OUT="docs/reference/schematic_parity_fix/extracts"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

export PCIE_M2_KICAD_PYTHON=1
export PCIE_M2_KICAD_CLI="${PCIE_M2_KICAD_CLI:-$(command -v kicad-cli)}"
export PCIE_M2_KICAD_ROOT="${PCIE_M2_KICAD_ROOT:-/usr/share/kicad}"
export PCIE_M2_KICAD_SYMBOLS="${PCIE_M2_KICAD_SYMBOLS:-/usr/share/kicad/symbols}"

echo "== 基线 revision: $BASELINE ($(git rev-parse "$BASELINE"))"
echo "== 工作区 HEAD: $(git rev-parse HEAD)"

# ── 0) 从基线 revision 取只读快照 ────────────────────────────────────────────
mkdir -p "$TMP/base"
git archive "$BASELINE" | tar -x -C "$TMP/base"

# ── 1) parity 四类计数（KiCad 原生 parity；验收判据按审计者方法） ────────────
render_parity() {  # $1=json $2=输出文件
  python3 - "$1" "$2" <<'PY'
import collections, json, sys
data = json.load(open(sys.argv[1]))
items = data.get("schematic_parity", []) or []
out = []
out.append(f"schematic_parity 总计: {len(items)}")
for kind, n in sorted(collections.Counter(i.get("type") for i in items).items()):
    out.append(f"  {kind}: {n}")
out.append("")
for i in items:
    out.append(f"[{i.get('type')}] {i.get('description')}")
    pos = i.get("pos")
    if pos:
        out.append(f"    pos=({pos.get('x')}, {pos.get('y')}) uuid={i.get('uuid')}")
open(sys.argv[2], "w").write("\n".join(out) + "\n")
PY
}

echo "== 1) parity"
(
  cd "$TMP/base"
  kicad-cli pcb drc --schematic-parity --severity-all --format json \
    -o "$TMP/parity_before.json" PCIe_to_M2.kicad_pcb >/dev/null 2>&1 || true
)
kicad-cli pcb drc --schematic-parity --severity-all --format json \
  -o "$TMP/parity_after.json" PCIe_to_M2.kicad_pcb >/dev/null 2>&1 || true
render_parity "$TMP/parity_before.json" "$OUT/parity_before_2026-09-15.txt"
render_parity "$TMP/parity_after.json" "$OUT/parity_after_2026-09-15.txt"

# ── 2) 几何零漂移 ───────────────────────────────────────────────────────────
echo "== 2) 几何零漂移"
python3 tools/verify_net_rename_zero_drift.py \
  --before-rev "$BASELINE" --after PCIe_to_M2.kicad_pcb \
  --declare H3.attr --declare H4.attr --declare H5.attr \
  --declare H6.attr --declare H7.attr > "$OUT/zero_drift_2026-09-15.txt"

# ── 3) Gerber / 钻孔 对照 ───────────────────────────────────────────────────
echo "== 3) Gerber / 钻孔"
mkdir -p "$TMP/gb_before" "$TMP/gb_after" "$TMP/dr_before" "$TMP/dr_after"
( cd "$TMP/base" && kicad-cli pcb export gerbers -o "$TMP/gb_before/" PCIe_to_M2.kicad_pcb >/dev/null )
( cd "$TMP/base" && kicad-cli pcb export drill   -o "$TMP/dr_before/" PCIe_to_M2.kicad_pcb >/dev/null )
kicad-cli pcb export gerbers -o "$TMP/gb_after/" PCIe_to_M2.kicad_pcb >/dev/null
kicad-cli pcb export drill   -o "$TMP/dr_after/" PCIe_to_M2.kicad_pcb >/dev/null
python3 tools/compare_gerber_exports.py \
  --before "$TMP/gb_before" --after "$TMP/gb_after" \
  --drill-before "$TMP/dr_before" --drill-after "$TMP/dr_after" \
  --out "$OUT/gerber_compare_2026-09-15.txt"
{
  echo "未归一化（原样）逐行对比分类（含钻孔）："
  grep -E "时间戳行|网络名注释行|其它实质差异行" "$OUT/gerber_compare_2026-09-15.txt"
} > "$OUT/gerber_rawdiff_2026-09-15.txt"

# ── 4) DRC / ERC ────────────────────────────────────────────────────────────
echo "== 4) DRC / ERC"
kicad-cli pcb drc --refill-zones --severity-all --format json \
  -o "$TMP/drc.json" PCIe_to_M2.kicad_pcb >/dev/null 2>&1 || true
kicad-cli sch erc --severity-all --format json \
  -o "$TMP/erc.json" PCIe_to_M2.kicad_sch >/dev/null 2>&1 || true
python3 - "$TMP/drc.json" "$TMP/erc.json" "$OUT/drc_erc_2026-09-15.txt" <<'PY'
import json, sys
drc = json.load(open(sys.argv[1]))
erc = json.load(open(sys.argv[2]))
erc_v = sum(len(s.get("violations", [])) for s in erc.get("sheets", []))
lines = [
    f"kicad-cli pcb drc --refill-zones --severity-all : violations {len(drc.get('violations', []))}"
    f" / unconnected {len(drc.get('unconnected_items', []))}"
    f" / parity {len(drc.get('schematic_parity', []))}",
    f"kicad-cli sch erc --severity-all                : violations {erc_v}"
    f"（图纸 {len(erc.get('sheets', []))} 张）",
]
open(sys.argv[3], "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
PY

# ── 5) 门禁复跑 ─────────────────────────────────────────────────────────────
echo "== 5) 门禁复跑"
GATES=(
  verify_export_ready audit_manufacturing_claims verify_outline_sync
  audit_jlc_dfm_constraints audit_external_pinmap audit_j2_orientation
  verify_2280_adapter_sync verify_j2_library_equivalence
  audit_reference_continuity audit_buck_footprint_thermal audit_high_speed_lengths
  audit_j1_dummy_no_copper audit_documented_bom verify_schematic_pcb_parity
)
: > "$OUT/gates_2026-09-15.txt"
for s in "${GATES[@]}"; do
  out=$(python3 "tools/$s.py" 2>&1) && rc=0 || rc=$?
  {
    echo "########## python3 tools/$s.py   (exit=$rc)"
    echo "$out" | grep -v 'property.h(607)' | tail -8
  } >> "$OUT/gates_2026-09-15.txt"
done
echo "== 完成；证据目录: $OUT"
