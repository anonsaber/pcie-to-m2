# 全板元件四源交叉核对表（BOM_CROSSCHECK）

> 生成日期：2026-09-04。比对源：① 原理图 `PCIe_to_M2.kicad_sch` 符号属性；② PCB `PCIe_to_M2.kicad_pcb` footprint 属性与 pad 网络（pcbnew 实测）；③ `docs/production/BOM.md` §1 汇总表；④ `tools/generate_jlc_bom_cpl.py` PARTS 权威定义。
>
> **2026-09-14 说明（部分失效）**：本表快照早于当日「PCIe 通道方向修正 + 3V3/3V3aux 拆分 + J2 14/16 补接」。J1 不再有 `PCIE_3V3_SLOT` 网络（A9/A10/B8/B10 已改为 NC），J2 14/16 增加 `+3V3`；下文 178 节点等计数以及 J1 行网络列表需重新生成本表后才能作为比对依据。
>
> 背景：立创 EDA 导入器会把 KiCad 符号属性错位（Value 被放进「名称」列、同符号同封装元件之间值/料号互相串位、PCB 网络显示为「-」，详见 EXPORT_GUIDELINES.md §4.2）。在立创里「应用修改」后，用本表核对全板元件，可确认无静默串值。

## 结论

- **全部 22 个原理图器件四源一致，未发现串值/串位错误；其中 21 个位号进入 SMT BOM/CPL，J1 是 PCB 板边金手指，不是贴装元件。**
- 原理图 netlist 与 PCB pad 网络逐节点精确匹配（178 节点；PCB 多出的 pad 均为 J2 机械孔与 H3–H5 安装孔，符合预期）。

## 逐元件对照

| 位号 | 功能 | 值 (原理图=PCB=BOM) | JLC 料号 | MPN | 封装 | PCB 网络 | 核对 |
|---|---|---|---|---|---|---|---|
| J2 | M.2 M-Key socket 4.2mm 67P right-angle | M2_M_Key_C601195 | C601195 | 91302-42-067RDM | UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195 | +3V3,DAS_DSS#,GND,PEDET,PER0_N,PER0_P,PER1_N,PER1_P,PER2_N,PER2_P,PER3_N,PER3_P,PERST#,PET0_N,PET0_P,PET1_N,PET1_P,PET2_N,PET2_P,PET3_N,PET3_P,PEWAKE#,REFCLK_N,REFCLK_P | ✅ 一致 |
| J1 | PCIe x8 机械（mechanical）长度 / x4 有效（active）板边 | PCIe_x8_mech_x4_active_edge | — | — | PCIe_x8_mech_x4_active_edge_candidate | +12V,GND,PER0_N,PER0_P,PER1_N,PER1_P,PER2_N,PER2_P,PER3_N,PER3_P,PERST#,PET0_N,PET0_P,PET1_N,PET1_P,PET2_N,PET2_P,PET3_N,PET3_P,PEWAKE#,PRSNT#,REFCLK_N,REFCLK_P | ✅ 预期差异（设计有意）；2026-09-14 起 A9/A10/B8/B10 为 NC，不再出现 PCIE_3V3_SLOT；2026-09-15 起原理图侧 Value 由 `PCIe_x4_Edge` 对齐为 PCB 侧封装条目名 `PCIe_x8_mech_x4_active_edge` |
| U1 | RT8296AHZSP 3A synchronous buck | RT8296AHZSP | C259730 | RT8296AHZSP | RT8296AHZSP_SOP8_EP_Option1_JLC_C259730 | +12V,BS,COMP,EN,FB,GND,SS,SW | ✅ 一致 |
| L1 | 3.3uH 6A Irms 9.5A Isat inductor | 3.3uH | C3002635 | CKST0603-3.3uH/M | L_CKST0603_7p4x6p6_JLC_C3002635 | +3V3,SW | ✅ 一致 |
| CIN1 | 10uF 50V X7R 1206 | 10uF | C5449000 | TCC1206X7R106K500HT | C_1206_3216Metric | +12V,GND | ✅ 一致 |
| CIN2 | 10uF 50V X7R 1206 | 10uF | C5449000 | TCC1206X7R106K500HT | C_1206_3216Metric | +12V,GND | ✅ 一致 |
| COUT1 | 22uF 16V X5R 0805 | 22uF | C76637 | C2012X5R1C226KT000E | C_0805_2012Metric | +3V3,GND | ✅ 一致 |
| COUT2 | 22uF 16V X5R 0805 | 22uF | C76637 | C2012X5R1C226KT000E | C_0805_2012Metric | +3V3,GND | ✅ 一致 |
| CSS1 | 100nF 50V X7R 0603 | 100nF | C282519 | TCC0603X7R104K500CT | C_0603_1608Metric | GND,SS | ✅ 一致 |
| CBOOT1 | 100nF 50V X7R 0603 | 100nF | C282519 | TCC0603X7R104K500CT | C_0603_1608Metric | BS,SW | ✅ 一致 |
| CCOMP1 | 3.3nF 50V X7R 0603 | 3.3nF | C1613 | CL10B332KB8NNNC | C_0603_1608Metric | COMP_RC,GND | ✅ 一致 |
| RCOMP1 | 13k 1% 0603 compensation resistor | 13k | C22797 | 0603WAF1302T5E | R_0603_1608Metric | COMP,COMP_RC | ✅ 一致 |
| RFB1 | 75k 1% 0603 feedback resistor | 75k | C23242 | 0603WAF7502T5E | R_0603_1608Metric | +3V3,FB | ✅ 一致 |
| RFB2 | 24k 1% 0603 feedback resistor | 24k | C23352 | 0603WAF2402T5E | R_0603_1608Metric | FB,GND | ✅ 一致 |
| REN1 | 100k 1% 0603 enable resistor | 100k | C25803 | 0603WAF1003T5E | R_0603_1608Metric | +12V,EN | ✅ 一致 |
| RACT1 | 2.2k 0603 activity LED resistor | 2.2k | C4190 | 0603WAF2201T5E | R_0603_1608Metric | +3V3,ACT_LED_A | ✅ 一致 |
| RPEDET1 | 4.7k 0603 PEDET pull-up（M.2 平台侧必需上拉，必须贴装） | 4.7k | C23162 | 0603WAF4701T5E | R_0603_1608Metric | +3V3,PEDET | ✅ 一致 |
| DACT1 | Green activity LED 0603 | GREEN | C84267 | NCD0603G1 | LED_0603_1608Metric | ACT_LED_A,DAS_DSS# | ✅ 一致 |
| C1 | 22uF 16V X5R 0805 | 22uF | C76637 | C2012X5R1C226KT000E | C_0805_2012Metric | +3V3,GND | ✅ 一致 |
| C2 | 22uF 16V X5R 0805 | 22uF | C76637 | C2012X5R1C226KT000E | C_0805_2012Metric | +3V3,GND | ✅ 一致 |
| C3 | 100nF 50V X7R 0603 | 100nF | C282519 | TCC0603X7R104K500CT | C_0603_1608Metric | +3V3,GND | ✅ 一致 |
| C4 | 100nF 50V X7R 0603 | 100nF | C282519 | TCC0603X7R104K500CT | C_0603_1608Metric | +3V3,GND | ✅ 一致 |

> 说明：`RPEDET1` 为 M.2 插座平台侧的 PEDET 上拉。按 PCI Express M.2 Spec §3.3.4.2，端接上拉由平台侧提供；模块侧 PCIe 模式下 PEDET 为 `NC`。本卡即该插座的平台侧，**必须贴装**。取证依据：`docs/reference/m2_pin69_pedet/PEDET_forensics_report.md`。

## 校验方法说明

- **值**：原理图 `Value` 与 PCB `Value` 规范化（忽略大小写/空格/连字符）后相等。BOM 值列是描述性长文本，仅展示不参与判定。J1 自 2026-09-15 起两侧统一为封装库条目名 `PCIe_x8_mech_x4_active_edge`（原原理图侧 `PCIe_x4_Edge` 与 PCB 侧不一致，已按「原理图 → PCB」方向对齐到 PCB 侧权威值；该值也是 `tools/prepare_production_board.py` 写板时使用的值）。
- **JLC 料号**：原理图 `JLCPCB` 属性 == PARTS `cnum` == BOM 表料号列（三者严格相等）。2026-09-15 起 PCB footprint 也携带与原理图一致的 `JLCPCB` 字段并同步 `Datasheet`（此前仅原理图侧有，导致 KiCad 原生 parity 报 21 项字段差异，已按「从原理图更新 PCB（含字段更新）」补齐）。J1 是 PCB 板边金手指、不是采购件，无料号，且已按此设为「排除 BOM / 排除坐标文件」。
- **封装**：原理图 `Footprint` 库名 == PCB footprint 库名（取 `:` 后短名比对）。
- **网络**：PCB 每 pad 网络与原理图 netlist 逐节点比对，统一去掉层级前缀 `/` 并把 `unconnected-*` 归一为未连接。

*本表与 EXPORT_GUIDELINES.md §4.2 配套维护；重新生成请运行 tools/ 下审计脚本或按本文方法更新。*
