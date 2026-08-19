# PCIe x4 to M.2 M-Key Adapter

PCIe Gen3 x4 to M.2 M-key NVMe adapter board, designed for JLCPCB 4-layer standard process.

## Quick Specs

| Parameter | Value |
|-----------|-------|
| Interface | PCIe Gen3 x4 → M.2 M-key |
| Board size | ~110mm × 38mm |
| Layers | 4 (JLCPCB 4-layer standard) |
| Thickness | 1.6mm |
| Impedance | 85Ω differential |
| Input power | +12V from PCIe slot |
| Output power | +3.3V @ 3A (RT8296AHZSP buck) |
| M.2 socket | UMAX 91302-42-067RDM (JLC C601195) |
| Gold fingers | Hard gold / ENIG, bevel, active x4 span only |
| Target module | M-key 2280 NVMe SSD; MT7916 compatible |

## Key Components

| Ref | Part | JLC/LCSC # |
|-----|------|------------|
| U1 | RT8296AHZSP 3A buck | C259730 |
| J2 | M.2 M-key 4.2mm socket | C601195 |
| L1 | 10uH power inductor | C3002639 |
| CIN1/2 | 10uF 50V 1206 X7R | C5449000 |
| COUT1/2 | 22uF 16V 0805 X5R | C76637 |

## Project Files

| File | Purpose |
|------|---------|
| docs/design/DESIGN.md | Electrical specification, pin map, power budget |
| docs/design/LAYOUT.md | Layout rules, stackup, DRC policy |
| docs/production/BOM.md | Bill of materials, power design, sourcing |
| docs/production/PRODUCTION.md | JLCPCB manufacturing plan |
| docs/tracking/OPEN_ITEMS.md | Single checklist of unfinished work before order |
| README.md | Root folders and files purpose, plus documentation maintenance rules |
| docs/references/PCIe_to_M2_REFERENCES.md | External datasheets, standards, sources |
| SPEC-PCIE-to-M.2.dxf | Mechanical board outline (DXF) |
| PCIe_to_M2.kicad_sch | Connected KiCad schematic; ERC-clean under project rules |
| PCIe_to_M2.kicad_pcb | KiCad PCB layout |
| PCIe_to_M2.kicad_pro | KiCad project settings |

---

## Project Structure

本文件是本项目目录结构和根目录文件用途的维护清单。项目是一个 PCIe Gen3 x4 到 M.2 M-Key 的 KiCad 硬件设计。

### 维护范围

- 本清单覆盖项目根目录下的所有一级目录和项目根目录文件。
- 子目录中的文件按其父目录的职责归类，不在本文件中逐个展开。
- 新增、删除、重命名根目录文件或一级目录，或改变其用途时，必须在同一次变更中更新本文件。
- 日期命名的候选、审查和生成物保留历史版本；除非目录职责改变，否则不需要因单个生成物增删而修改本文件。
- `.git/` 等版本控制元数据不属于项目交付内容；`.DS_Store`、本地状态、历史快照和可复现产物由 `.gitignore` 忽略，也不纳入 Git 交付内容。

### 一级目录

| 目录 | 作用 |
| --- | --- |
| `.history/` | KiCad/编辑过程的本地历史快照；已被 `.gitignore` 忽略，不是设计源文件。 |
| `.trace/` | 项目协作或追踪上下文文件，保存当前设计工作的辅助状态和历史备份；仅本地保留。 |
| `docs/` | 项目文档总目录，按设计、生产、跟踪和参考资料分类。 |
| `libraries/` | 项目本地 KiCad 封装库目录，包含评审占位封装和生产候选封装。 |
| `PCIe_to_M2-backups/` | KiCad 工程历史 ZIP 备份；用于本地回溯，不作为当前设计输入，也不提交 Git。 |
| `artifacts/` | 临时或通用构建产物的预留目录；内容可重新生成，不提交 Git。 |
| `audit/` | PCB 审查证据、路由候选、DRC 报告、器件/装配检查图及审查预览；属于本地可复现审查产物，不提交 Git。 |
| `bom/` | BOM、JLC/LCSC 选型审查，以及当前和历史 BOM/CPL 预览数据；由正式 PCB/原理图和工具重新生成，不提交 Git。 |
| `datasheets/` | 外部器件数据手册、机械图纸和 EasyEDA/JLC 本地数据，按供应商或数据类型分类。 |
| `fabrication/` | Gerber、钻孔和阻抗要求等制造预览包；属于可从正式 PCB 重新生成的本地候选输出，不提交 Git。 |
| `outputs/` | 工具生成的分析输出，例如阻抗要求工作簿和预览图；内容不提交 Git，但保留其中的生成脚本源码 `pcie-to-m2-jlc-impedance/build_impedance_requirement.mjs`。 |
| `review/` | 面向人工检查的 PCB 前后视 SVG/PNG 和讨论图；属于可重新生成的本地预览，不提交 Git。 |
| `tools/` | 修改、布线、审计、BOM/CPL 生成、预览和机械同步校验等项目自动化脚本。 |

### 根目录及项目文件

#### 项目说明与工程文档

| 文件 | 作用 |
| --- | --- |
| `README.md` | 项目简介、关键规格、主要器件和文档入口。本文件记录一级目录和根目录文件用途，并规定结构变更时同步更新。 |
| `docs/design/DESIGN.md` | 电气设计规格、机械约束、PCIe/M.2 引脚映射、供电预算和验收条件。 |
| `docs/design/LAYOUT.md` | 层叠、阻抗、差分对、回流路径、布线、DRC 和 J1/DXF 同步规则。 |
| `docs/production/BOM.md` | 元器件清单、Buck 电源设计、封装候选、JLC/LCSC 采购策略和风险。 |
| `docs/production/PRODUCTION.md` | JLCPCB 制造方案、生产就绪度、BOM/CPL、Gerber、金手指和下单前检查。 |
| `docs/tracking/OPEN_ITEMS.md` | 下单前未完成事项、阻塞项、风险和验证进度的单一清单。 |
| `docs/references/PCIe_to_M2_REFERENCES.md` | 外部标准、数据手册、连接器、器件和制造资料的参考矩阵。 |

#### KiCad 设计源文件

| 文件 | 作用 |
| --- | --- |
| `PCIe_to_M2.kicad_pro` | KiCad 工程配置、设计规则和工程级设置。 |
| `PCIe_to_M2.kicad_sch` | 当前正式原理图，定义连接关系、器件和网络。 |
| `PCIe_to_M2.kicad_pcb` | 当前正式 PCB，定义板框、封装、铜层、布线、铺铜和制造相关几何。 |
| `SPEC-PCIE-to-M.2.dxf` | PCB 机械外形的 DXF 交换文件；须与 PCB `Edge.Cuts` 按项目规则保持同步。 |
| `fp-lib-table` | 工程本地封装库映射，注册 `libraries/Custom.pretty` 和 `libraries/Production.pretty`。 |

#### 检查、状态和历史文件

| 文件 | 作用 |
| --- | --- |
| `.gitignore` | Git 忽略规则，排除编辑器交换文件、KiCad 本地状态、备份/历史快照和可复现产物。 |
| `PCIe_to_M2.drc.rpt` | KiCad PCB DRC 报告快照；可重新运行 DRC 生成，不提交 Git。 |
| `PCIe_to_M2.erc.rpt` | KiCad 原理图 ERC 报告快照；可重新运行 ERC 生成，不提交 Git。 |
| `PCIe_to_M2.kicad_prl` | KiCad 项目本地会话/界面偏好；仅本地保留，不是电路设计的权威来源。 |
| `PCIe_to_M2.kicad_pcb.backup` | PCB 编辑过程的备份版本；仅本地保留。 |
| `PCIe_to_M2.kicad_pcb.stale` | 标记为过期的 PCB 历史版本；仅本地用于追溯或比较。 |
| `PCIe_to_M2.kicad_sch.stale` | 标记为过期的原理图历史版本；仅本地用于追溯或比较。 |
| `PCIe_to_M2.trace_pcb` | PCB 追踪/协作工具使用的辅助状态文件；仅本地保留。 |
| `PCIe_to_M2.trace_pcb.backup` | PCB 追踪辅助状态的备份；仅本地保留。 |
| `PCIe_to_M2.trace_sch` | 原理图追踪/协作工具使用的辅助状态文件；仅本地保留。 |
| `PCIe_to_M2.trace_sch.backup` | 原理图追踪辅助状态的备份；仅本地保留。 |

### 文件归属原则

- 当前可编辑设计以 `PCIe_to_M2.kicad_sch` 和 `PCIe_to_M2.kicad_pcb` 为准。
- 设计意图和约束分别以 `docs/design/DESIGN.md`、`docs/design/LAYOUT.md`、`docs/production/BOM.md`、`docs/production/PRODUCTION.md` 和 `docs/tracking/OPEN_ITEMS.md` 为准；审查目录中的候选文件不能替代它们。
- `audit/`、`bom/`、`fabrication/`、`outputs/` 和 `review/` 中的内容由工具或审查流程生成，修改正式设计后应按相关文档重新生成；这些目录仅本地保留，不进入 Git，`outputs/` 中的生成脚本源码除外。
- `libraries/` 中的封装变更必须同步检查 `fp-lib-table`、原理图/PCB引用以及 BOM/CPL。

### 变更维护检查

每次提交涉及以下变化时，检查并更新本文件：

- 根目录新增、删除、重命名文件。
- 新增、删除、重命名一级目录，或改变一级目录职责。
- 某个根目录文件从“正式源文件”变为“候选/历史/生成物”，或反向变化。
- 工具链改变了 `audit/`、`bom/`、`fabrication/`、`outputs/` 或 `review/` 的职责。
- 新增可由正式设计和工具重新生成的报告、预览、缓存、备份或会话状态文件。

更新后应确认：

1. 根目录实际存在的一级目录都有对应条目。
2. 根目录实际存在的项目文件都有对应条目。
3. 文档中的“当前正式文件”与实际 KiCad 工程状态一致。
