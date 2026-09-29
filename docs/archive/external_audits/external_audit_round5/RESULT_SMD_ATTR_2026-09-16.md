# 第五轮外部审计① 结果：20 个贴装器件补 SMD 封装属性（只改属性，零几何改动）

- 日期：2026-09-16
- 基线提交（改动前）：`634d14a07df8162872a3e3c2310e8b1b2283284f`
- 依据：第五轮外部审计发现①（Lead 已独立复现）：`kicad-cli pcb export pos --smd-only` 仅导出 J2 一个位号；根因是 20 个贴装器件在 `.kicad_pcb` 中 `attributes=0`（无 `SMD` 亦无 `TH` 位），按「仅导出 SMD」重新导出会漏掉它们。
- 约束：只动 20 个贴装器件；`J1`（金手指，EXCL_POS+EXCL_BOM）与 `H3–H7`（机械/定位孔）不动。
- 证据包：`docs/reference/external_audit_round5/extracts/smd_attr_apply_2026-09-16.txt`

---

## 1. 改动

`PCIe_to_M2.kicad_pcb`：20 个贴装器件的 `(footprint ...)` 块内 `(layer "F.Cu")` 行后插入一行 `(attr smd)`（与 `J2` 既有写法一致，`attr` 值 0 → 2）。

**位号清单（20）**：`C1 C2 C3 C4 CBOOT1 CCOMP1 CIN1 CIN2 COUT1 COUT2 CSS1 DACT1 L1 RACT1 RCOMP1 REN1 RFB1 RFB2 RPEDET1 U1`

git diff 仅 20 行新增，无其他删除/修改（唯一变动即 20 个 `+\t\t(attr smd)`）。

**未动**：`J1`、`H3`、`H4`、`H5`、`H6`、`H7` 的 `attrs` 保持原样（`J1`=EXCL_POS+EXCL_BOM，H3–H7=机械/定位孔）。

## 2. 验收结论

| 项 | 要求 | 实测 | 结论 |
|---|---|---|---|
| S1 | 板内 27 封装属性：`SMD`=**21**（20 新增 + 既有 `J2`）、`TH`=**0**、`EXCL`=**6**（`J1` + `H3–H7`） | 用 `pcbnew` 遍历 27 个封装实测：21 SMD、0 TH、6 EXCL（`J1/H3/H4/H5/H6/H7`） | 通过 |
| S2 | `kicad-cli pcb export pos --smd-only` 导出 21 位号，且与无过滤导出的**贴装器件集合**一致 | smd-only 导出 = 21 行（J2 20 pads + C1/C2/C3/C4/CBOOT1/CCOMP1/CIN1/CIN2/COUT1/COUT2/CSS1/DACT1/L1/RACT1/RCOMP1/REN1/RFB1/RFB2/RPEDET1/U1）；无过滤导出 = J1(43) + 上述 21 器件 + H3–H5(PTH)；两集合**贴装器件部分逐位号一致** | 通过 |
| S3 | `kicad-cli pcb export pos`（无过滤，`generate_jlc_bom_cpl.py` 所用方式）位号不变 | 27 位号齐全；再生成 BOM/CPL 预览：CPL **21 行**（`J1/H3/H4/H5` 按排除位规则不进入）、BOM **14 行**（PARTS 唯一料号，对应 21 个 Designator 与 CPL 完全一致）、CPL Designator 集合 == BOM Designator 联合集合（21），脚本 `exit=0`（产物写入 `bom/jlc_preview_current/`，与 HEAD 字节一致，无 diff） | 通过 |
| S4 | 几何零漂移：焊盘/走线/过孔/铜区/网络签名不变，仅 20 个封装的 `attr` 位变化 | `tools/verify_net_rename_zero_drift.py --before-rev HEAD --declare <20 个 .attr>`：footprints 27/27、pads 183/183、tracks 652/652（总长 2171.308894 mm）、vias 93/93、zones 6/6、nets 34/34、铜填充面积 6131.482546 mm² **全部逐项一致、差值 0**；已声明差异 = 20 条 `X.attr: 0 → 2`，**无未声明差异** | 通过 |
| S5 | 制造图形零变化：生产路径 Gerber（`--board-plot-params`，11 层）逐字节一致；ERC 0 | `9849566` 口径 11 层 + `gbrjob` 去日期行后**逐字节一致（difflines=0）**；`kicad-cli sch erc --severity-all` = 0 violations | 通过 |
| S6 | DRC 无新增错误 | `--refill-zones`（发布口径）与 `--severity-all` 均：**0 unconnected、0 Footprint errors、0 Error**；仅 4 条既有 warning（`H6/H7` 的 2×`missing_courtyard` + 2×`npth_inside_courtyard`，即整改⑪ A-1 显式登记项，与本次改动无关、数量不变） | 通过 |
| S7 | 14 + 1 门禁全过 | 15 道（`verify_export_ready / audit_manufacturing_claims / verify_outline_sync / audit_jlc_dfm_constraints / audit_external_pinmap / audit_j2_orientation / verify_2280_adapter_sync / verify_j2_library_equivalence / audit_reference_continuity / audit_buck_footprint_thermal / audit_high_speed_lengths / audit_j1_dummy_no_copper / audit_documented_bom / verify_schematic_pcb_parity` + 第 15 道 `audit_document_drift`）全部 `exit=0` | 通过 |

## 3. 复现

完整命令与原始输出见证据包 `extracts/smd_attr_apply_2026-09-16.txt`（§I 复现命令）。

```bash
cd /home/okabe/Repo/pcie-to-m2
export PCIE_M2_KICAD_PYTHON=1 PCIE_M2_KICAD_CLI=/usr/bin/kicad-cli \
       PCIE_M2_KICAD_ROOT=/usr/share/kicad PCIE_M2_KICAD_SYMBOLS=/usr/share/kicad/symbols
kicad-cli pcb export pos --smd-only -o /tmp/pos_smd.csv PCIe_to_M2.kicad_pcb   # 期望 21 位号
kicad-cli pcb export pos -o /tmp/pos_all.csv PCIe_to_M2.kicad_pcb             # 期望 27 位号
python3 tools/generate_jlc_bom_cpl.py                                          # CPL 21 行 / BOM 14 行(21 Designator)
kicad-cli pcb drc --refill-zones -o /tmp/drc.rpt PCIe_to_M2.kicad_pcb         # 0 unconnected
kicad-cli sch erc --severity-all -o /tmp/erc.rpt PCIe_to_M2.kicad_sch         # 0 violations
python3 tools/verify_net_rename_zero_drift.py --before-rev HEAD --after PCIe_to_M2.kicad_pcb \
  --declare C1.attr --declare C2.attr --declare C3.attr --declare C4.attr \
  --declare CBOOT1.attr --declare CCOMP1.attr --declare CIN1.attr --declare CIN2.attr \
  --declare COUT1.attr --declare COUT2.attr --declare CSS1.attr --declare DACT1.attr \
  --declare L1.attr --declare RACT1.attr --declare RCOMP1.attr --declare REN1.attr \
  --declare RFB1.attr --declare RFB2.attr --declare RPEDET1.attr --declare U1.attr
```

## 4. 回滚

`git revert <本次提交>` 即恢复到 20 个器件 `attributes=0` 的原状（会恢复 `--smd-only` 仅导出 `J2` 的行为）；本改动与几何/连接/Gerber 完全解耦（S4/S5 已证）。

## 5. 边界

- 仅改 `PCIe_to_M2.kicad_pcb` 的 20 个 `(attr smd)` 行；原理图/网络/走线/层叠/封装几何均未动。
- `bom/jlc_preview_current/` 再生成后与 HEAD 字节一致（无 diff），未纳入本次提交。
- `docs/tracking/OPEN_ITEMS.md` 未改动（由 Lead 统一登记）。
