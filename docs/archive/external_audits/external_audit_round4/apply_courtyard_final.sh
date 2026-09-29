#!/usr/bin/env bash
# 整改⑪ 最终 courtyard 口径（可复现）：为板内 26 个缺 courtyard 的封装中除 H6/H7 以外的
# 24 个补 F.CrtYd。H6/H7 按裁决 A-1 视为机械孔，不设 courtyard。
#
# 用法： bash apply_courtyard_final.sh <in.kicad_pcb> <out.kicad_pcb> [report.txt]
set -euo pipefail
IN="$1"; OUT="$2"; REP="${3:-/dev/null}"
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# 高密度区（与相邻器件铜皮/本体最小间隙 < 0.50mm）：按 IPC-7351「最小密度」档 0.10mm 外扩
DENSE="CSS1 L1 U1 RACT1 DACT1 CIN1 CIN2 CBOOT1 RFB1 RFB2 CCOMP1 RCOMP1"
dense_args=()
for r in $DENSE; do dense_args+=(--margin "$r=0.10"); done

python3 "$DIR/apply_courtyard.py" "$IN" -o "$OUT" --report "$REP" \
  --default-caliber union --default-margin 0.25 --exclude H6,H7 \
  "${dense_args[@]}" \
  --caliber CSS1=pad  --margin CSS1=0.00 \
                     --margin L1=0.00 \
  --caliber RACT1=body --caliber DACT1=body \
  --caliber RFB1=body  --caliber RFB2=body \
  --caliber CCOMP1=body --caliber RCOMP1=body \
  --margin CCOMP1=0.00 --margin RCOMP1=0.00
