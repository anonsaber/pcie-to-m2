# 预案 A：26 个封装补 `F.CrtYd`（courtyard）

> 状态：**预案，未执行**。本文件只描述「如果裁决要做，怎么做、怎么验收」。
> 对应第四轮审核条目 ① 的 courtyard 部分。任务 `01a0a4c6` 不改设计。

---

## 1. 目标

消除 `missing_courtyard` 告警：板内 27 个封装中，**26 个没有 `F.CrtYd` 图形**，只有 `J2` 有。

- 命令与原始输出：`extracts/drc_severity_restore_2026-09-15.txt`
- 计数：`missing_courtyard` = 26（`27 − 1`，唯一的 1 是 `J2`）

**courtyard 的作用**：器件**摆放/装配占位**边界。`F.CrtYd` 是图形层，**不进入任何 Gerber 铜层/丝印层**，也不参与电气连接。

---

## 2. 现状与参照

| 项 | 事实 |
| --- | --- |
| 有 courtyard 的封装 | `J2`（4 段 `fp_line` 矩形：`±11.20 × ±4.80` mm，线宽 `0.05` mm，层 `F.CrtYd`，`PCB` 文件 2641–2680 行） |
| 缺 courtyard 的封装 | 26 个，见 §4 |
| 本仓相关规则值 | `missing_courtyard = ignore`、`courtyards_overlap = error`、`malformed_courtyard = error`、`npth_inside_courtyard = ignore`（`PCIe_to_M2.kicad_pro`） |

`J2` 的 courtyard 是**风格参照**：矩形 4 边、`0.05 mm` 线宽、`F.CrtYd` 层。

---

## 3. 建议尺寸（附录表）

`extracts/courtyard_sizes_suggested_2026-09-15.txt`（脚本 `plan_a_courtyard_sizes.py`，只读）给出每个封装按「**焊盘外包矩形 + 四边各 0.25 mm**、0.05 mm 取整」的建议外框：

| 位号 | 库:封装名 | 焊盘外包 (mm) | 建议 CrtYd（半宽 × 半高） |
| --- | --- | --- | --- |
| `C3` `C4` `CBOOT1` `CCOMP1` `CSS1` `RACT1` `RCOMP1` `REN1` `RFB1` `RFB2` `RPEDET1` | 0603（含 `LED_SMD:LED_0603_1608Metric`） | 2.600 × 0.600 | `±1.55 × ±0.55`（3.10 × 1.10） |
| `DACT1` | `LED_SMD:LED_0603_1608Metric` | 2.600 × 0.600 | `±1.55 × ±0.55`（3.10 × 1.10） |
| `C1` `C2` | `Capacitor_SMD:C_0805_2012Metric` | 2.900 × 1.450 | `±1.70 × ±1.00`（3.40 × 2.00） |
| `COUT1` `COUT2` | `Capacitor_SMD:C_0805_2012Metric` | 2.900 × 1.250 | `±1.70 × ±0.90`（3.40 × 1.80） |
| `CIN1` `CIN2` | `Capacitor_SMD:C_1206_3216Metric` | 4.100 × 1.600 | `±2.30 × ±1.05`（4.60 × 2.10） |
| `L1` | `Production:L_CKST0603_7p4x6p6_JLC_C3002639` | 8.400 × 3.500 | `±4.45 × ±2.00`（8.90 × 4.00） |
| `J1` | `Production:PCIe_x8_mech_x4_active_edge_candidate` | 33.700 × 4.300 | `±17.10 × ±2.40`（34.20 × 4.80） |
| `U1` | `Production:RT8296AHZSP_SOP8_EP_Option1_JLC_C259730` | 6.600 × 4.360 | `±3.55 × ±2.45`（7.10 × 4.90） |
| `H3` | `Custom:M2_2260_standoff_GND_H3` | 6.000 × 6.000 | `±3.25 × ±3.25`（6.50 × 6.50） |
| `H4` `H5` | `Custom:M3_NPTH_3.4mm` | 3.400 × 3.400 | `±1.95 × ±1.95`（3.90 × 3.90） |
| `H6` | `Custom:J2_Locating_Hole_1p10mm` | 1.100 × 1.100 | `±0.80 × ±0.80`（1.60 × 1.60） |
| `H7` | `Custom:J2_Locating_Hole_1p60mm` | 1.600 × 1.600 | `±1.05 × ±1.05`（2.10 × 2.10） |

> 该表是**建议值**。执行时须按器件**本体（丝印 / `F.Fab`）** 复核：本体大于焊盘外包者以本体为准；连接器 `J1` 需在机械配合面上取值。附录表已注明此免责。

---

## 4. 逐位号清单（26 个）

```
H3, CSS1, RACT1, DACT1, L1, RPEDET1, J1, U1, CIN1, H5, H6, C4, C2,
H7, CIN2, RFB1, CCOMP1, CBOOT1, H4, RCOMP1, C1, REN1, COUT2, C3, RFB2, COUT1
```

（来源：`extracts/drc_severity_restore_2026-09-15.txt`；顺序即报告顺序）

---

## 5. 可执行步骤（预案）

### 5.1 路径一：KiCad 封装编辑器（推荐，逐封装人工复核本体）

1. 复制一份工程到临时目录，**在副本上操作**，先跑一次基线 DRC。
2. 对每个封装：打开封装编辑器 → 绘制 `F.CrtYd` 矩形（线宽 `0.05 mm`，四边闭合）→ 保存。
3. 同时把该 courtyard **回写进对应的库文件**（本板封装来源：`Custom` / `Production` / 全局库），
   否则下次「从库更新」会把 courtyard 丢掉。
4. 逐封装复核：本体不含在框外的部分；相邻器件的 courtyard 不重叠（见 §6）。
5. 全部完成后跑 §7 的验收。

### 5.2 路径二：脚本批量加矩形（快，但尺寸是计算值）

1. 用 `plan_a_courtyard_sizes.py` 的建议尺寸生成 `(fp_line ...)` 块（`F.CrtYd`，`0.05 mm`）。
2. 在**副本**上把 `fp_line` 追加进各封装的 `(footprint ...)` 块（保留原有 `uuid` 风格，新图形用新 `uuid`）。
3. 跑 §7 验收；`courtyards_overlap` 必须为 0。

> 两条路径都必须**先副本、后验收、再回灌到本仓**；本预案不执行。

---

## 6. 关键风险（务必先裁决）

### 6.1 `H6` / `H7` 落在 `J2` 的 courtyard 内

现状（既有，非新引入）：

```
[npth_inside_courtyard] NPTH pad of H6 在 J2 的 courtyard 内
[npth_inside_courtyard] NPTH pad of H7 在 J2 的 courtyard 内
```

若给 `H6`/`H7` 补 courtyard，则 `H6`/`H7` 的 courtyard 会与 `J2` 的 courtyard **重叠**，触发 `courtyards_overlap`（本仓 = **error**），使总数从「26 减到 0」变成「26 减到 0 但新增 2 个 error」。

**建议（供裁决，三选一）**：

| 方案 | 做法 | 结果 |
| --- | --- | --- |
| A-1 | `H6`/`H7` 用「**机械孔**」处理：记入 `board_only` / 不参与装配检查，本类封装不加 courtyard，并在文档中记录为有意选择 | 只能消除 24 个；剩余 2 个必须显式记录 |
| A-2 | 给 `H6`/`H7` 加 courtyard，同时把 `courtyards_overlap` 对「孔-器件」这一对做**允许处理**（例如用 rule area / 规则例外） | 26 个全消，但需要新增规则配置，须单独评审 |
| A-3 | 只给 `H6`/`H7` 中不重叠的一个加，另一个记录 | 中间态，不推荐 |

本预案**不预设选择**；执行前需负责人裁决。

### 6.2 `J1` 与 `U1`/`L1` 的空间

`J1` 建议框 34.20 × 4.80 mm，是板内最长的一条；须检查是否与 `U1`（7.10 × 4.90）或 `L1`（8.90 × 4.00）的 courtyard 重叠。这是「生成后跑 DRC」必须抓到的项。

### 6.3 不得改变 Gerber

`F.CrtYd` 不出 Gerber。但**路径二**的脚本若误写别的层（例如 `F.SilkS`）就会污染丝印。验收必须以「Gerber 零差异」卡住（见 §7）。

---

## 7. 验收条件（必须全部满足）

| # | 条件 | 判定命令 |
| --- | --- | --- |
| V1 | `missing_courtyard` 从 26 → 0（或按 §6.1 裁决后的目标值） | `kicad-cli pcb drc --severity-all`，在**副本**上并恢复规则为 `warning` |
| V2 | `courtyards_overlap` 保持 0；`malformed_courtyard` 保持 0 | 同上 |
| V3 | **铜层 Gerber 逐字节零差异** | `python3 tools/compare_gerber_exports.py before/ after/`，要求 `other == 0` |
| V4 | 丝印层 Gerber 零差异（courtyard 不应进丝印） | 同上 |
| V5 | 原生 schematic-parity 不变（4 类仍为 0） | `kicad-cli pcb drc --schematic-parity --severity-all` |
| V6 | 几何零漂移对照：仅「新增 courtyard 图形」一项，无任何焊盘/走线/过孔/铜皮变化 | `tools/verify_net_rename_zero_drift.py` 或既有零漂移脚本 |
| V7 | 库文件同步：`Custom` / `Production` / 用到的全局库副本中的对应封装也带上相同 courtyard | 抽查 + `lib_footprint_issues` 不新增 |

**关键**：V3/V4 是「只有 courtyard 类告警变化」的**硬证明**；任何铜层/丝印差异都视为不合格。

---

## 8. 回滚

- 全部改动集中在 `F.CrtYd` 图形与库文件；回滚 = `git revert <commit>`。
- 回滚后必须重跑 §7 的 V1–V7，确认回到基线（`missing_courtyard` 26 / 其余不变）。

---

## 9. 工作量与影响面估计（供排期）

| 项 | 估计 |
| --- | --- |
| 涉及封装数 | 26（其中 2 个待裁决，见 §6.1） |
| 涉及文件 | `PCIe_to_M2.kicad_pcb` + 3 类库文件（`Custom` / `Production` / 全局库本地副本） |
| 铜层影响 | 0（预期） |
| 主要风险 | `courtyards_overlap` 新增（`H6`/`H7`↔`J2`、`J1`↔`U1`/`L1`）、漏写库文件导致下次库更新丢失 |
