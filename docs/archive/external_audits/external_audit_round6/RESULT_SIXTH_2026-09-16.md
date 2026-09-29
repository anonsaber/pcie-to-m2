# 外部审查第 6 轮：①②③ 整改结果与验收证据（2026-09-16）

- 提交：`a889e10`（① 器件本体包络分离 + 第 16 号门禁）→ `a1b73f4`（②③ 规则翻回 + BOM/CPL 改指 + 归因勘误）。落盘基线 commit `a1b73f4`。
- KiCad 10.0.5 Linux；环境变量 `PCIE_M2_KICAD_PYTHON=1 PCIE_M2_KICAD_CLI=/usr/bin/kicad-cli PCIE_M2_KICAD_ROOT=/usr/share/kicad PCIE_M2_KICAD_SYMBOLS=/usr/share/kicad/symbols`（缺 1 个即报 `KiCad CLI not found`）。
- 复现命令与逐项数据见 `extracts/`；本文件只给结论与关键数值。

## ① 器件本体包络分离（commit `a889e10`）

| 项 | 整改前 | 整改后 |
|---|---|---|
| CSS1 中心 | (10.90, 11.40)，与 L1 本体重叠 | (12.30, 12.20) |
| CSS1↔L1 净距 | Y 向 −0.25 mm（本体重叠） | **+0.30 mm（Y 向，门禁判据）**；X 向两包络重叠 3.70 mm 属正常（CSS1 本体位于 L1 的 X 跨域内） |
| L1 / CSS1 板内 F.CrtYd | L1 `±4.2×±3.3`、CSS1 `±1.3×±0.3`（均小于本体，DRC 漏检根因） | L1 `±3.75×±3.55`、CSS1 `±1.1×±0.7`（覆盖数据手册最大外形，另留 0.20~0.25 mm） |
| 第 16 号门禁 | 不存在 | `tools/audit_body_envelope.py` 新增，并注册为 `tools/generate_manufacturing_preview.py` 的 `AUDITS` 第 16 项 |

16 号门禁判据：包络来源优先级 = **数据手册最大外形（内置表，最高）** → 板内 `F.Fab` → 库 `F.Fab` → courtyard 代理（输出中标注）；**焊盘并集不作本体来源**（同网焊盘有意重叠会误判）。两两净距判据：`< 0` = 本体重叠、报 `OVERLAP` 并 `exit 1`；`0.01–0.30` = "紧凑"提示项、不改变 `exit`；`≥ 0.30` 通过。

落盘态结果：

- 重叠（`clearance < 0`）：**0 条，exit=0**。
- 紧凑提示项（`0 ≤ gap < 0.30`）：**3 条**（`CCOMP1↔RCOMP1` +0.000、`U1↔CBOOT1` +0.180、`U1↔CIN1` +0.283），全部为既有布局的 SMD 焊盘邻接（功能约束型贴近），属提示项、不改变 `exit`。
- 证据：`extracts/audit_body_envelope_r6.txt`（落盘态，含全部 21 个器件的包络来源）；`extracts/body_envelope_2026-09-16.txt`（含整改前基线 `a889e10^` 复跑的 FAIL 复现 + 紧凑项说明）。

## ② 规则翻回 + 库属性 + mismatch 归零（commit `a1b73f4`）

| 项 | 整改前 | 整改后 |
|---|---|---|
| `board.design_settings.diff_pair_dimensions[0].width` | `0.123` | `0.1575` |
| `lib_footprint_mismatch` DRC 规则 | `ignore` | `warning` |
| `Production:RT8296AHZSP_SOP8_EP_Option1_JLC_C259730` attr | `exclude_from_pos_files` | `smd exclude_from_pos_files` |
| `Production:L_CKST0603_7p4x6p6_JLC_C3002639` attr | 无 `(attr ...)` 行 | `smd` |
| `Custom:M2_2260_standoff_GND_H3` attr | 无 `(attr ...)` 行 | `exclude_from_pos_files exclude_from_bom` |
| `Custom:M3_NPTH_3.4mm`（H4/H5 共用） attr | 无 `(attr ...)` 行 | `exclude_from_pos_files exclude_from_bom` |
| U1 board 内副本图形 | 缺 3 个（`F.SilkS` 圆点 / `F.SilkS` 边线 / `F.Fab` 矩形） | 与库图形集完全一致 |
| U1 `F.SilkS` 定位圆点 | 库 `(-2.25,-2.25)` r=0.15 | 库与 board 同步为 `(-2.25,-2.5)` r=0.10 |

### `lib_footprint_mismatch` 归因

`a889e10` 之前落盘态 DRC 为 4 条 warning（H6/H7 `missing_courtyard` + H6/H7 `npth_inside_courtyard`），规则项 `lib_footprint_mismatch` 为 `ignore`，因此落盘态从未出现该 violation。规则翻回后，若在图形/attr 补齐之前单独运行，DRC 会复现 **4 条** `lib_footprint_mismatch`（H3、H4、H5、U1）：

- `H3` / `H4` / `H5`：**两个 Custom 库文件在板内导出后丢失整个 `(attr ...)` 行**，属**结构性缺失**，非 attr 取值差异。对照实验（见下）证明这是根因。
- `U1`：board 内副本缺 3 个图形元素（库有），图形集不对齐。

本次提交把规则翻回与补齐同批落地，故落盘态 `lib_footprint_mismatch` = 0。

### 对照实验（attr 结构性存在性 vs attr 取值）

| 配置 | `lib_footprint_mismatch` | `silk_over_copper` |
|---|---|---|
| 落盘态（a1b73f4，库 attr 行齐 + U1 图形齐 + 圆点归位） | 0 | 0 |
| 仅回退 2 个 Custom 库文件 attr 行（`M3_NPTH_3.4mm` + `M2_2260_standoff_GND_H3`），保留 U1 图形与圆点修正 | **3**（H3/H4/H5） | 0 |
| 仅回退库与 board 两处 U1 圆点为 `(-2.25,-2.25)` r=0.15，保留 attr 与 U1 图形 | 0 | **1**（圆点落入 pad 1 焊盘矩形内） |

三条实测结论：

1. **attr 取值不比较**：H6/H7 的库↔board 值差异（库有 `exclude_from_pos_files exclude_from_bom`、board 副本为 `board_only exclude_from_pos_files exclude_from_bom`）不触发 mismatch；仅改 attr 取值亦不影响计数。
2. **attr 行存在性比较**：库文件缺失整个 `(attr ...)` 行属结构差异，会触发 mismatch（对照实验 3 条）。
3. **U1 圆点位置比较**：库↔board 圆点位置必须一致，否则触发 mismatch；且圆点落在 pad 1 焊盘矩形内会触发 `silk_over_copper`。两条同时成立——位置不一致时 mismatch 先出现，位置一致但落在铜上时 `silk_over_copper` 出现。

H6/H7 既有 Custom 库 `J2_Locating_Hole_1p10mm` / `J2_Locating_Hole_1p60mm` 的 `(attr exclude_from_pos_files exclude_from_bom)` 已按 board 副本对齐写法；本次仅补齐 H3 与 `M3_NPTH_3.4mm`（H4/H5 共用）两个丢失 attr 行的库文件。

### 线宽项的影响边界

`diff_pair_dimensions[0].width`（`0.123→0.1575`）与 `net_settings.net_classes.PCIE_DIFF` 的 `diff_pair_width`（`c71f0af` 已改 `0.1575`）在本轮都不触碰任何已存在的走线/过孔/铺铜几何——前者是"新建差分对"的默认线宽，后者是 DRC 校验基准。九对 PCIE_DIFF P/N 的既有线宽（`0.15 / 0.17 / 0.20 / 0.80`）与长度/skew 保持 `c71f0af` 状态，`tools/audit_high_speed_lengths.py` 逐项复测一致；`--refill-zones` 铺铜面积不变（走线未动）。

## ③ BOM/CPL 封装列改指 + 重生成（commit `a1b73f4`）

- `tools/generate_jlc_bom_cpl.py` 的 `PARTS`：14 合并行 → **21 逐位号行**（18 无源件逐位号拆分；`J2`/`U1`/`L1` 仍为 1 行）。无源件脚位改指 `Production:PCIE_M2_<ref>@20260916`（JLC 本地库，`LCSC`/`Value`/`Comment` 不变）。
- `docs/production/BOM.md`：18 处无源件脚位同步改指（原 `Capacitor_SMD:C_*` / `Resistor_SMD:R_*` / `LED_SMD:LED_*` 等官方库前缀已 0 残留）；另新增顶部"封装列来源"说明与 §4 脚位口径注。
- `tools/audit_documented_bom.py` 已注册为 `AUDITS` 第 4 项，逐位号校验 21 refs × 12 个唯一 C-number 的 BOM.md / JLC_CN_EVIDENCE.md 覆盖。

## 验收数据（V1–V9）

| # | 验收项 | 命令 / 判据 | 结果 |
|---|---|---|---|
| V1 | 落盘态 DRC | `kicad-cli pcb drc --severity-all --refill-zones --format json` | FOUND: **4** violations = H6/H7 `missing_courtyard` + H6/H7 `npth_inside_courtyard`（⑪ A-1，非新增）；`lib_footprint_mismatch` 0、`silk_over_copper` 0、`courtyards_overlap` 0 |
| V2 | DRC 错误 / 未连接 | 同上 | errors **0**，unconnected **0** |
| V3 | ERC | `kicad-cli sch erc --severity-all PCIe_to_M2.kicad_sch` | `0 errors  0 warnings` |
| V4 | 原理图-PCB 一致性 | `tools/verify_schematic_pcb_parity.py` | exit=0；native parity 0 项，board_only 28 项（H3–H7 等），J1 判定项均不变 |
| V5 | 高速长度/skew | `tools/audit_high_speed_lengths.py` | exit=0；九对 PCIE_DIFF P/N 长度/skew 与 `c71f0af` 基线逐项一致 |
| V6 | 铜层零漂移 | `tools/compare_gerber_exports.py --before <a889e10 导出> --after <本树导出>` | Gerber 12/12 集合一致；**铜层 `F_Cu`/`In1_Cu`/`In2_Cu`/`B_Cu`、`F/B_Mask`、`F/B_Paste`、`Edge_Cuts`、`job.gbrjob` 逐字节不变**；唯一文本层差异 = `F_Silkscreen`（+18 行 = U1 新增圆点弧 + 顶边线，`F.Fab` 矩形不导出） |
| V7 | 钻孔零漂移 | 同上 `--drill-before/--drill-after` | 4/4（`PCIe_to_M2-PTH.drl` + `PCIe_to_M2-NPTH.drl` + 2× map）归一化后逐行一致，几何/孔径/钻孔指令行 0 差异 |
| V8 | BOM/CPL | `tools/generate_jlc_bom_cpl.py` → `tools/generate_manufacturing_preview.py --skip-gerber --skip-drc --skip-zone --skip-preview` → `tools/audit_documented_bom.py` | 21 rows（21 refs：18 无源逐位号 + U1/J2/L1），check PASS，全部 mismatch dict 为空 |
| V9 | 全部门禁 | 14 项 `AUDITS` + `verify_lib_footprint_equivalence` + `verify_2280_adapter_sync` | **16/16 exit=0**（`AUDITS` 含第 16 项 `audit_body_envelope`） |

补充证据：

- `tools/verify_lib_footprint_equivalence.py`：2 条 note（`J2` L 方向 / 定位柱方向，`a1b73f4` 已记录）+ 2 条 OK（`CSS1` / `L1`），0 FAIL。
- `tools/verify_2280_adapter_sync.py`：`PASS`。
- `tools/audit_document_drift.py`：`ALL DOC DRIFT CHECKS PASS`。
- `tools/audit_manufacturing_claims.py`：`PASS`。
- `tools/audit_jlc_dfm_constraints.py`：`PASS`。
- `tools/audit_buck_footprint_thermal.py`：`PASS`。
- `tools/audit_reference_continuity.py`：`ACCEPTANCE PASS`，0 findings（DAS_DSS#/PET3_N 已登记 `ACCEPTED_PROXIMITY` 键 `("DAS_DSS#","PET3_N")`，允许量 0.040 mm，2026-09-14，见 `docs/tracking/OPEN_ITEMS.md`）。
- `tools/audit_j2_orientation.py`：`PASS`。
- `tools/audit_external_pinmap.py`：`PASS`。
- `tools/audit_j1_dummy_no_copper.py`：`PASS`。
- `tools/verify_outline_sync.py`：`PASS`。
- `tools/verify_export_ready.py`：PASS。
- 禁用词（误报 / 放行 / 豁免）在 `a889e10..a1b73f4` diff 新增行中计数 **0**。

## 遗留与边界

1. H6/H7 的 `missing_courtyard` + `npth_inside_courtyard` 共 4 条 warning 属⑪ A-1 既有已知项（`docs/tracking/OPEN_ITEMS.md` 登记），非本轮新增。
2. U1 圆点归位后与 pad 1 焊盘净距 > 0，仍在 `CrtYd` 内；`F.Fab` 矩形 `±1.95×±2.5` 不进入 Gerber 生产层集（属 `F.Fab` 装配层，12 层生产层集内不含 `F.Fab`）。
3. `F.Courtyard` 层新增 CSS1/L1 边界线属整改①（`a889e10` 已含），courtyard 不在 12 层生产层集内，故不出现在 V6 的 Gerber 比较范围。
4. ③ 的 `bom/jlc_preview_current/*` 属 `bom/` 忽略目录（`git check-ignore` 命中 `.gitignore:19:bom/`），不入库；`tools/audit_documented_bom.py` 的注册项 4 直接校验其上游 `docs/production/BOM.md`。
