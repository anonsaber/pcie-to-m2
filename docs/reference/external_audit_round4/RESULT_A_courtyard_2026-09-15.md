# 整改⑪ 结果：courtyard 落地（恢复 2 条严重度 + 24 个封装补 `F.CrtYd` + 本地库回写）

- 日期：2026-09-15
- 基线提交：`c2e39f09771ad889f006131500b85ca4239fa80b`
- 证据包：`docs/reference/external_audit_round4/extracts/courtyard_apply_2026-09-15.txt`
  （sha256 `67b99f35c7bf41e66abf576ce08d9a277acac022acffe0d49db30fb7ad794c2f`）
- 依据：Lead 裁决「执行① courtyard」，冲突按 **A-1** 处理（`H6`/`H7` 视为机械孔、不设 courtyard，并显式登记）。
- 约束：严格不改设计。铜层/丝印/阻焊/钢网/外框几何与连接零改动，改动仅限 `F.CrtYd` 图形、`.kicad_pro` 的两条严重度、以及本地库 `.kicad_mod` 的 courtyard。

---

## 1. 交付内容

| # | 文件 | 改动 |
|---|---|---|
| 1 | `PCIe_to_M2.kicad_pro` | 仅两条：`missing_courtyard` `ignore`→`warning`；`npth_inside_courtyard` `ignore`→`warning`。其余（`courtyards_overlap`=`error`、`malformed_courtyard`=`error`、`lib_footprint_*`）保持原值不变。 |
| 2 | `PCIe_to_M2.kicad_pcb` | 为 **24** 个封装（26 减去 `H6`/`H7`）补 `F.CrtYd`：4 段闭合矩形、线宽 `0.05 mm`、层 `F.CrtYd`。`J2` 原有 courtyard 保持不动。 |
| 3 | `libraries/Custom.pretty/M2_2260_standoff_GND_H3.kicad_mod` | 回写 courtyard（`H3`）。 |
| 4 | `libraries/Custom.pretty/M3_NPTH_3.4mm.kicad_mod` | 回写 courtyard（`H4`/`H5`）。 |
| 5 | `libraries/Production.pretty/PCIe_x8_mech_x4_active_edge_candidate.kicad_mod` | 回写 courtyard（`J1`）。 |
| 6 | `libraries/Production.pretty/RT8296AHZSP_SOP8_EP_Option1_JLC_C259730.kicad_mod` | 回写 courtyard（`U1`，替换旧图形）。 |
| 7 | `libraries/Production.pretty/L_CKST0603_7p4x6p6_JLC_C3002639.kicad_mod` | 回写 courtyard（`L1`，替换旧图形）。 |

工具与文档（同目录）：`apply_courtyard.py`、`apply_courtyard_final.sh`（板内生成）、`writeback_courtyard_libs.sh`（本地库回写）、`verify_courtyard_lib_equivalence.py`（V7 校验）。

### 1.1 系统库不参与回写（18 个无源器件）

`C1–C4`、`CBOOT1`、`CCOMP1`、`CIN1`、`CIN2`、`COUT1`、`COUT2`、`CSS1`、`DACT1`、`RACT1`、`RCOMP1`、`REN1`、`RFB1`、`RFB2`、`RPEDET1` 共 **18** 个封装的源库为 KiCad 官方全局库（`Capacitor_SMD`、`Resistor_SMD`、`LED_SMD`）。**源库为系统库、不入本仓，故无回写；板内 courtyard 不受库更新影响。**
`/usr/share/kicad/**` 全程未改动。

---

## 2. 最终采用的 courtyard 口径

默认口径：

> **本体（`F.Fab` 外框；无 `F.Fab` 时用标称本体尺寸）∪ 焊盘外包矩形，外扩 0.25 mm**，坐标对齐到 0.05 mm 栅格。

高密度区（`U1` 周边及 `J1` 邻域）从 0.25 mm 收紧到 0.10 mm，个别最紧位号改用更小口径。最终逐位号口径如下（完整表见证据包 §G.1）：

| ref | 库 | 口径 | courtyard 尺寸 (w×h mm) |
|---|---|---|---|
| C1 | C_0805_2012Metric | union | 3.900 / 1.800 |
| C2 | C_0805_2012Metric | union | 3.900 / 1.800 |
| C3 | C_0603_1608Metric | union | 2.700 / 1.500 |
| C4 | C_0603_1608Metric | union | 2.700 / 1.500 |
| CBOOT1 | C_0603_1608Metric | union | 2.400 / 1.200 |
| CCOMP1 | C_0603_1608Metric | **body** | 1.600 / 0.800 |
| CIN1 | C_1206_3216Metric | union | 4.300 / 1.800 |
| CIN2 | C_1206_3216Metric | union | 4.300 / 1.800 |
| COUT1 | C_0805_2012Metric | union | 3.400 / 1.800 |
| COUT2 | C_0805_2012Metric | union | 3.400 / 1.800 |
| CSS1 | C_0603_1608Metric | **pad** | 2.600 / 0.600 |
| DACT1 | LED_0603_1608Metric | **body** | 1.800 / 1.000 |
| H3 | M2_2260_standoff_GND_H3 | union | 6.500 / 6.500 |
| H4 | M3_NPTH_3.4mm | union | 3.900 / 3.900 |
| H5 | M3_NPTH_3.4mm | union | 3.900 / 3.900 |
| J1 | PCIe_x8_mech_x4_active_edge_candidate | union | 34.200 / 4.800 |
| J2 | UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195 | — | 已存在，跳过 |
| L1 | L_CKST0603_7p4x6p6_JLC_C3002639 | union（margin 0） | 8.400 / 6.600 |
| RACT1 | R_0603_1608Metric | **body** | 1.800 / 1.000 |
| RCOMP1 | R_0603_1608Metric | **body** | 1.600 / 0.800 |
| REN1 | R_0603_1608Metric | union | 3.100 / 1.300 |
| RFB1 | R_0603_1608Metric | **body** | 1.800 / 1.000 |
| RFB2 | R_0603_1608Metric | **body** | 1.800 / 1.000 |
| RPEDET1 | R_0603_1608Metric | union | 3.100 / 1.300 |
| U1 | RT8296AHZSP_SOP8_EP_Option1_JLC_C259730 | union | 6.800 / 5.200 |

口径选择过程（可复现）：先按「焊盘外包 ∪ 本体 + 0.25 mm」统一生成并跑 DRC；高密度区出现 `courtyards_overlap`，按 Lead 指定路径**逐位号收紧**（12 个最密位号降到 0.10 mm，`CSS1`/`L1`/`CCOMP1`/`RCOMP1` 降到 0.00 mm，`RACT1`/`DACT1`/`RFB1`/`RFB2`/`CCOMP1`/`RCOMP1` 改用本体法），迭代至 `courtyards_overlap` = 0。**未通过放宽规则掩盖重叠。** 所有收紧均在同一条「本体 ∪ 焊盘外包」家族内完成，`J1` 对 `U1`/`L1`/邻近 0603 逐项复核后取 `34.200 × 4.800`。生成结果连续两次运行逐字节一致（确定性）。

### 2.1 A-1 例外登记（`H6`/`H7`）

`H6`（`26.85, 24.00`）与 `H7`（`26.85, 4.00`）为 M.2 连接器定位孔，按 **A-1** 视为机械孔，**不设 courtyard**。它们是 `missing_courtyard` 由 26 降到 2 之后仅存的两条；同时其 NPTH 落在 `J2` 的 courtyard 内，构成 2 条 `npth_inside_courtyard`。这两类条目在恢复严重度后为 `warning` 级，属显式登记项，非设计缺陷：

- `missing_courtyard`：`H6`、`H7`（2 条，机械孔无本体外包需求）。
- `npth_inside_courtyard`：`H6`/`H7` 的 NPTH 位于 `J2` courtyard 内（2 条，与现状一致，未随本次改动增减）。

---

## 3. 验收结论（V1–V8）

| 项 | 要求 | 实测 | 结论 |
|---|---|---|---|
| **V1** | `missing_courtyard` 26 → 2，且仅 `H6`/`H7` | BEFORE 26 条；AFTER 2 条，位号为 `H6`、`H7`（原始 DRC 见证据包 §A.1/§A.2/§A.6） | 通过 |
| **V2** | `courtyards_overlap` = 0 且 `malformed_courtyard` = 0 | 改动前后均为 0 条 | 通过 |
| **V3** | 铜层 Gerber 逐字节一致 | `F_Cu`/`B_Cu`/`In1_Cu`/`In2_Cu` 归一化后一致；钻孔集合一致。注：本次比对导出用了**显式层表**，故额外产出 `PCIe_to_M2-F_Courtyard.gbr`；该文件**不属于生产层集**，亦从未进入制造包——见 **§3.1**。 | 通过 |
| **V4** | 丝印零差异 | `F_Silkscreen`/`B_Silkscreen` 归一化后一致（未出现在差异清单） | 通过 |
| **V5** | 原理图/PCB 一致性 4 类仍为 0 | `net mismatches=0`；未连接焊盘 0；封装错误 0；`verify_schematic_pcb_parity` = PASS | 通过 |
| **V6** | 几何零漂移 | footprints 27/27、pads 183/183、tracks 456/456、vias 88/88、zones 6/6、nets 34/34，逐项一致；走线总长 2184.351561 mm 与铜填充面积 6131.679898 mm² 差值 0 | 通过 |
| **V7** | 本地库与板内封装一致（≥ `H3`/`H4`/`H5`/`J1`/`U1`/`L1`） | 6/6 `OK`（焊盘签名 + courtyard 矩形逐项一致），`V7: PASS` | 通过 |
| **V8** | 14/14 闸门 `exit=0` | 14 道全部 `exit=0` | 通过 |

补充说明：

- 严重度恢复后，交付口径 DRC（仅两条恢复为 `warning`）报告共 4 条 `warning`：2 条 `missing_courtyard`（`H6`/`H7`）+ 2 条 `npth_inside_courtyard`（`H6`/`H7`），无 Error。
- V3/V4 以 `tools/compare_gerber_exports.py` 的**归一化**结果为权威判定（md5 直接比对会包含每次导出的时间戳表头，不能作为判定依据）。
- 证据包 §H 给出全部复现命令。

### 3.1 澄清：courtyard **不会进入生产 Gerber**（口径更正）

上文 V3 提到的 `PCIe_to_M2-F_Courtyard.gbr` **不代表制造包多出一层**，应予澄清。实测事实如下（Lead 独立复核 + 本节复现）：

- **生产层集固定为 11 层**，由 `PCIe_to_M2.kicad_pro` 的 `board-plot-params` 决定，**根本不含 `F.Courtyard`**：
  `F_Cu`、`In1_Cu`、`In2_Cu`、`B_Cu`、`F_Mask`、`B_Mask`、`F_Paste`、`B_Paste`、`F_Silkscreen`、`B_Silkscreen`、`Edge_Cuts`（+ `gbrjob`）。
- 以生产路径 `kicad-cli pcb export gerbers --board-plot-params` 对 `9849566^` 与 `9849566` 各导一次：**11 个 `.gbr` 去掉日期行后逐字节一致，difflines = 0**（`F_Cu`、`B_Silkscreen` 等归一化内容哈希完全相同）。
- `fabrication/jlcdfm_preview_*/`（`gerbers/` 与 `package/`）历来只有上述 11 层 + 钻孔（`-PTH.drl`/`-NPTH.drl`），**从未存在 Courtyard 文件**。
- 因此 `F_Courtyard.gbr` 只是**比对导出**使用显式层表时的副产物；courtyard 图形在制造路径上**不可能到达板厂**。

> 复现：
> ```bash
> kicad-cli pcb export gerbers --board-plot-params -o <out>/ <board>   # 仅 11 层，无 Courtyard
> find fabrication -iname '*courtyard*'                                # 0 命中
> ```
> 原文抽取：`extracts/courtyard_apply_2026-09-15.txt`（该文件为 immutable 原始抽取，本节不修改其内容，仅作口径澄清）。

---

## 4. 回滚

1. `git revert <本次提交>`（或 `git checkout <基线提交> -- PCIe_to_M2.kicad_pcb PCIe_to_M2.kicad_pro libraries/`）。
2. 如需仅回滚严重度：把 `.kicad_pro` 中 `missing_courtyard`、`npth_inside_courtyard` 改回 `ignore`。
3. 板内 courtyard 与库回写同源生成，可整体撤销而不影响铜层/丝印（V3/V4 已证明与几何解耦）。

---

## 5. 边界与后续

- 本次只做 courtyard 与两条严重度的落地，**未改动任何走线、焊盘、层叠、孔径、外形、丝印**。
- `H6`/`H7` 的例外登记维持 A-1 精神，后续如需变更连接器定位孔定义，应连带复核本登记。
- `docs/tracking/OPEN_ITEMS.md` 由 Lead 维护，本任务未改动。
