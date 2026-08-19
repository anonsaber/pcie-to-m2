# PCIe x4 to M.2 M-Key Adapter

这是一个将 PCIe Gen3 x4 接口转换为 M.2 M-Key 接口的 NVMe 适配器板项目，目标制造工艺为 JLCPCB 四层标准工艺。

项目当前以 KiCad 正式原理图和 PCB 为设计依据；BOM、制造、布局、电气约束和待办事项分别由项目文档维护。审查图、历史 PCB、BOM/CPL、Gerber 和报告均属于可重新生成的辅助产物，不替代正式设计文件。

## 项目规格

| 参数 | 当前目标 |
| --- | --- |
| 接口 | PCIe Gen3 x4 -> M.2 M-Key |
| 板尺寸 | 约 110 mm x 38 mm |
| 层数 | 4 层，JLCPCB 标准工艺 |
| 板厚 | 1.6 mm |
| 差分阻抗 | 85 ohm |
| 输入电源 | PCIe 插槽提供 +12 V |
| 输出电源 | RT8296AHZSP Buck，+3.3 V / 3 A |
| M.2 插座 | UMAX 91302-42-067RDM，JLC C601195 |
| 金手指 | Hard gold / ENIG，带倒角，只有有效 x4 区域使用有效接触铜箔 |
| 目标模块 | M-Key 2280 NVMe SSD，兼容性目标包括 MT7916 |

## 主要器件

| 位号 | 器件 | JLC/LCSC 编号 |
| --- | --- | --- |
| U1 | RT8296AHZSP，3 A Buck | C259730 |
| J2 | M.2 M-Key，4.2 mm 插座 | C601195 |
| L1 | 10 uH 功率电感 | C3002639 |
| CIN1/2 | 10 uF / 50 V / 1206 / X7R 输入电容 | C5449000 |
| COUT1/2 | 22 uF / 16 V / 0805 / X5R 输出电容 | C76637 |

## 正式设计入口

### KiCad 和机械源文件

| 文件 | 用途 |
| --- | --- |
| `PCIe_to_M2.kicad_pro` | KiCad 工程配置、设计规则和工程级设置。 |
| `PCIe_to_M2.kicad_sch` | 当前正式原理图，定义器件、网络和连接关系；在项目规则下 ERC-clean。 |
| `PCIe_to_M2.kicad_pcb` | 当前正式 PCB，定义板框、封装、铜层、布线、铺铜和制造几何。 |
| `SPEC-PCIE-to-M.2.dxf` | PCB 机械外形 DXF；必须按项目规则与 PCB `Edge.Cuts` 保持同步。 |
| `fp-lib-table` | KiCad 本地封装库映射，注册 `libraries/Custom.pretty` 和 `libraries/Production.pretty`。 |

### 项目文档

| 文件 | 用途 |
| --- | --- |
| `README.md` | 项目简介、规格、主要器件、正式文件入口、仓库结构和维护规则。 |
| `docs/design/DESIGN.md` | 电气设计规格、机械约束、PCIe/M.2 引脚映射、供电预算和验收条件。 |
| `docs/design/LAYOUT.md` | 层叠、阻抗、差分对、回流路径、布线、DRC 和 J1/DXF 同步规则。 |
| `docs/production/BOM.md` | 当前正式 BOM、Buck 电源设计、封装核对、JLC/LCSC 采购策略和风险。 |
| `docs/production/PRODUCTION.md` | JLCPCB 制造方案、生产就绪度、BOM/CPL、Gerber、金手指和下单前检查。 |
| `docs/production/POWER_VALIDATION.md` | 电源架构、理论计算、原型测试计划、实测数据和电源验证结论。 |
| `docs/tracking/OPEN_ITEMS.md` | 下单前未完成事项、阻塞项、风险和验证进度的单一清单。 |
| `docs/tracking/REJECTED_OPTIONS.md` | 已淘汰、替换、拒绝和未进入正式设计的历史方案及其影响。 |
| `docs/tracking/SCHEMATIC_PARITY_REVIEW.md` | `--schematic-parity` warning 分类、关键网络人工复核和 waiver 记录。 |
| `docs/references/PCIe_to_M2_REFERENCES.md` | 外部标准、数据手册、连接器、器件和制造资料的参考矩阵。 |

## 仓库结构

以下是项目根目录一级目录的职责。本清单覆盖一级目录和项目根目录文件；子目录中的文件按父目录职责归类，不逐个展开。带有“本地”或“可重新生成”说明的目录不属于 Git 交付内容。

| 目录 | 职责 |
| --- | --- |
| `.history/` | KiCad/编辑过程的本地历史快照；由 `.gitignore` 忽略，不是设计源文件。 |
| `.trace/` | 项目协作或追踪上下文及历史备份；仅本地保留。 |
| `docs/` | 项目文档总目录，按设计、生产、跟踪和参考资料分类。 |
| `libraries/` | 项目本地 KiCad 封装库，包含评审占位封装和生产候选封装。 |
| `PCIe_to_M2-backups/` | KiCad 工程历史 ZIP 备份；仅用于本地回溯，不作为当前设计输入。 |
| `artifacts/` | 临时或通用构建产物预留目录；当前为空，内容可重新生成。 |
| `audit/` | PCB 审查证据、路由候选、DRC 报告、器件/装配检查图和审查预览；本地可复现。 |
| `bom/` | BOM、JLC/LCSC 选型审查和当前/历史 BOM/CPL 预览；由正式 PCB/原理图及工具重新生成。 |
| `datasheets/` | 外部器件数据手册、机械图纸和 EasyEDA/JLC 本地数据。 |
| `fabrication/` | Gerber、钻孔、阻抗要求等制造预览包；可从正式 PCB 重新生成。 |
| `outputs/` | 工具生成的分析输出、阻抗工作簿和预览图；其中的生成脚本源码例外保留。 |
| `review/` | 面向人工检查的 PCB 前后视 SVG/PNG 和讨论图；可重新生成。 |
| `tools/` | 修改、布线、审计、BOM/CPL 生成、预览和机械同步校验脚本。 |

## 当前文件归属

### 当前权威来源

- 当前可编辑设计以 `PCIe_to_M2.kicad_sch` 和 `PCIe_to_M2.kicad_pcb` 为准。
- 设计意图和约束以 `docs/design/DESIGN.md`、`docs/design/LAYOUT.md`、`docs/production/BOM.md`、`docs/production/PRODUCTION.md` 和 `docs/tracking/OPEN_ITEMS.md` 为准。
- `libraries/` 中的封装变更必须同步检查 `fp-lib-table`、原理图/PCB 引用以及 BOM/CPL。
- 审查目录中的历史或实验文件不能替代正式 KiCad 设计或项目文档。

## 当前总体结论

当前项目只能进行嘉立创预审，不能直接下单。正式 PCB、原理图和本地报告记录了主要连接、布线和规则检查结果；本次环境未安装 KiCad CLI，未重新运行 DRC/ERC，因此以下记录不能冒充本次独立复核。以下问题仍阻塞下单：

- J1 的 110 mm x 38 mm 金手指倒角/硬金/ENIG、x8 机械长度、有效 x4 金手指和 dummy x4 无铜区域尚未获得明确人工制造确认。
- `--schematic-parity` 的 180 条 warning 尚未完成逐类和关键网络人工复核。
- RT8296AHZSP 电源尚未完成原型启动、纹波、瞬态、温升、压降、电感饱和和持续满载实测。
- 关键功率器件、连接器和扩展库装配条件仍需在下单前使用最新嘉立创国内站资料重新确认。

当前保留完整的输入滤波、输出滤波、补偿、软启动、反馈、使能和 M.2 去耦网络，不以减少元件数量作为优化目标。

### 本地状态和历史文件

以下文件可能存在于本地，但不提交 Git：

| 文件 | 用途 |
| --- | --- |
| `.gitignore` | 排除编辑器交换文件、KiCad 本地状态、备份/历史快照和可复现产物。 |
| `PCIe_to_M2.drc.rpt` | KiCad PCB DRC 报告快照，可重新运行 DRC 生成。 |
| `PCIe_to_M2.erc.rpt` | KiCad 原理图 ERC 报告快照，可重新运行 ERC 生成。 |
| `PCIe_to_M2.kicad_prl` | KiCad 本地会话/界面偏好，不是电路设计权威来源。 |
| `PCIe_to_M2.kicad_pcb.backup` | PCB 编辑过程备份。 |
| `PCIe_to_M2.kicad_pcb.stale` | 过期 PCB 历史版本，用于本地追溯或比较。 |
| `PCIe_to_M2.kicad_sch.stale` | 过期原理图历史版本，用于本地追溯或比较。 |
| `PCIe_to_M2.trace_pcb` / `.backup` | PCB 追踪/协作辅助状态及备份。 |
| `PCIe_to_M2.trace_sch` / `.backup` | 原理图追踪/协作辅助状态及备份。 |

`outputs/pcie-to-m2-jlc-impedance/build_impedance_requirement.mjs` 是生成脚本源码，不属于生成结果，因此保留在 Git；同目录下的工作簿、预览图和运行时依赖不提交。

## 生成物和工作流

- `audit/`、`bom/`、`fabrication/`、`outputs/` 和 `review/` 中的内容由工具或审查流程生成。
- 修改正式设计后，应按相关文档和 `tools/` 脚本重新生成这些本地产物。
- `PCIe_to_M2.drc.rpt` 和 `PCIe_to_M2.erc.rpt` 是检查快照，不能替代重新运行 DRC/ERC。
- `.git/` 等版本控制元数据和 `.DS_Store` 等操作系统元数据不属于项目交付内容。

## 文档维护规则

当发生以下变更时，必须在同一次变更中更新本 README：

- 根目录或一级目录新增、删除、重命名，或目录职责发生变化。
- 正式源文件、候选文件、历史文件和生成物之间的归属发生变化。
- 文档、封装库、工具脚本或生成目录的路径发生变化。
- 工具链改变了 `audit/`、`bom/`、`fabrication/`、`outputs/` 或 `review/` 的职责。
- 新增可由正式设计和工具重新生成的报告、预览、缓存、备份或会话状态文件。
- 日期命名的候选、审查和生成物保留本地历史版本；除非目录职责改变，否则不需要因单个生成物增删而修改本 README。

更新后确认：

1. 实际存在的一级目录都有对应说明。
2. 实际存在的项目文件都有对应说明。
3. README 中的路径与工程、脚本和 `fp-lib-table` 一致。
4. 当前正式文件与实际 KiCad 工程状态一致。
