# PCIe x4 to M.2 M-Key Adapter

这是一个把标准 PCIe 插槽转换成 M.2 M-Key 插座的四层适配器板。电路板按 PCIe Gen3 x4 完整布线；外形因为安装空间特殊，底部保留 x8 的机械长度，但只有前 x4 区域有电气金手指。

## 先看结论

当前设计已经完成原理图、PCB 布线和本地规则检查，但**还不能直接下单**。2026-08-30 经批准将未使用的右端缩短，正式板框现为 `99.3 x 38 x 1.6 mm`；板载固定点改为 2260，2280 卡通过外置 3D 打印转接件固定。此后差分线已切换为 `JLC04161H-3313` 对应的 0.1575 mm 几何；本地 DRC、网络一致性、J2 朝向以及 PCB/DXF 外形和孔位双向校验均重新通过。嘉立创任务 `DFMP2608300272` 只证明 2026-08-30 的旧 1080 Gerber：该包当时识别为 4 层、1.6 mm、99.3 x 38 mm、金手指“有”且全部 DFM 危险为 0，但不能放行当前 3313 制造文件。下单前仍需用最新 Gerber 完成新的在线 DFM、锁定订单参数并闭环人工装配路线。

目前已经证明：

- KiCad 10.0.5 下 ERC 为 0、DRC 为 0、未连接焊盘为 0；
- 原理图与 PCB 的已连接引脚逐项比对为 0 差异；
- 独立的 PCIe/M.2 外部引脚映射检查通过，并锁定 J1 A 面在 B.Cu、B 面在 F.Cu；
- PCB 板框与 DXF 的外形和机械孔双向比对通过，当前边界为 99.3 x 38 mm；
- 当前 BOM 有 14 条合并物料、21 个贴装位置，全部有明确嘉立创料号；
- BOM/CPL 生成工具会同时拒绝位号、数值、封装或嘉立创料号不一致的版本；
- 2026-08-24 14:30 CST 已从嘉立创国内 SMT 元件库逐页重新核验 14/14 个装配料号；商品编号、制造商型号和封装均匹配，且当时均显示有库存；
- 正式 BOM 与国内站证据矩阵的自动覆盖检查通过：21/21 个贴装位号、14/14 个 C-number、MPN 和正式封装均有对应记录；
- L1 曾使用不匹配的通用焊盘，现已按 C3002639 国内详情页所链接图纸的推荐焊盘修正；
- J1 后半段 dummy 舌片已设置为四层禁铜，并由自动检查确认无焊盘、走线、过孔、铺铜和阻焊开窗；完整 x8 插入边的两个内层另有 `1.60 mm` 斜边禁铜带。
- PCIe CEM 5.1 明确给出 x4 电气宽度配更长机械外形、且更长区段可不放置手指的实现例；本项目的 x8 机械/x4 有效结构据此通过标准结构审查。
- 嘉立创公开规则说明阻焊开窗只有与外层铜重合才会形成露铜/沉金；官方回复还明确说明无铜开窗只露 FR-4 基材，而 FR-4 具有良好的电气绝缘性能。dummy 区四层无铜，因此“不漏铜、不镀金、保持绝缘”已经证据化 PASS；绿油覆盖只影响额外表面保护和外观，不是首板电气放行条件。
- 嘉立创官方阻抗计算器已按 4 层、1.6 mm、外层 1 oz、内层 0.5 oz、85 ohm、6 mil 间距复算：`JLC04161H-3313` 给出的线宽 6.2 mil，与正式 PCB 的 0.1575 mm 一致；下单时必须锁定同一层叠和参数。原 `JLC04161H-1080` 的 4.84 mil 几何已因免费打样限制废弃；免费券路线对 85 ohm 选择页面的 `+/-20%` 选项，其确切交付含义仍须在最终订单中核对。
- 2026-08-30 的历史纯 CAM 包已分离 97 个 PTH 与 4 个 NPTH；官方分析数据逐孔确认 NPTH 类型且当时在线全部 DFM 危险为 0。该结论不适用于后续 3313 Gerber。

首板下单前尚未完成：

- 若选择嘉立创 SMT，当前 BOM/CPL 的匹配、方向和旋转是否正确；
- 订单是否锁定 `JLC04161H-3313`、外层 1 oz、内层 0.5 oz、85 ohm、`+/-20%`、不做厚度方向斜边和 1 µin 沉金，且没有自动替代；
- 嘉立创 SMT 页面因板高小于 70 mm 要求增加工艺边；必须证明工艺边可在贴片后移除且不改变 `99.3 x 38 mm` 成品板框、不遮挡 J1，才能选择 SMT 装配。
- 修改前在线“常规微割顺拼”自动在上下各加 `16 mm` 工艺边，下工艺边会占用 J1 插入边，因此该默认方案已经判定为 FAIL。路线 A 只能使用不接触 J1 的自定义可拆结构，路线 B 为只制 PCB 后人工装配。

首板到货后的量产放行验证（不阻塞首板下单）：

- 嘉立创刚性板厚公差为 +/-10%；到板后必须测量金手指区厚度，只有 `1.44..1.70 mm` 才进入插槽试验；
- RT8296A 电源在真实 3 A 动态负载下的纹波、温升和稳定性；
- J2 本地 pin-1/插入轴和 LED 的本地极性/旋转已经锁定；首件机械配合、实际发光行为以及真实 PCIe Gen3 x4 链路训练结果仍只能靠实物确认。

建议第一次阅读按这个顺序：

1. 本 README：理解项目是什么、当前走到哪里；
2. `docs/tracking/OPEN_ITEMS.md`：只看真正阻塞下单的事项；
3. `docs/production/ASSEMBLY_ROUTES.md`：选择嘉立创 SMT 可拆工艺边或人工装配路线；
4. `docs/production/JLC_CN_EVIDENCE.md`：查看每个料号和金手指结论的国内嘉立创证据；
5. `docs/production/J1_BEVEL_REQUIREMENTS.md`：查看金手指斜边、内层禁铜和绝对禁止事项；
6. `docs/design/DESIGN.md`：查看完整电气与机械要求；
7. `docs/design/EDA_INTEROPERABILITY_RULES.md`：查看位号、机械对象、制造层表达、跨 EDA 导入和证据分级的硬规则；
8. `docs/production/POWER_VALIDATION.md`：电源计算、模型结论和首板到货后的实测步骤；
9. `docs/verification/ELECTRICAL_SIMULATION_2026-09-03.md`：电源平均模型与 PCIe 参数分析、结果和适用边界。

项目以 `PCIe_to_M2.kicad_sch` 和 `PCIe_to_M2.kicad_pcb` 为正式设计。文档解释设计意图，BOM/CPL 告诉贴片厂购买和放置什么，Gerber/预览图属于可重新生成结果，不能反过来替代正式设计。

> 如果当前机器没有 KiCad，可以整理文字和证据，但不能把 ERC、DRC、板框同步或 BOM/CPL 状态改成 PASS。设计发生变化后，必须回到安装了 KiCad 的机器重新运行项目检查并重新导出制造文件。

### 最少术语

| 术语 | 在本项目中的意思 |
| --- | --- |
| 原理图 | 说明哪些元件和引脚在电气上相连。 |
| PCB | 说明元件实际放在哪里、焊盘多大、铜线怎样走。 |
| ERC | 检查原理图连接是否违反已知电气规则；通过不代表实物一定工作。 |
| DRC | 检查 PCB 间距、短路、未连接和板框等规则；通过不代表制造商一定接受特殊工艺。 |
| BOM | 物料表，告诉贴片厂每个位号应买哪个器件。 |
| CPL | 坐标表，告诉贴片厂器件放置面、位置和旋转角度。 |
| 金手指 | 插入 PCIe 插槽并与插槽弹片接触的裸露金属焊盘。 |
| dummy 区 | 为保持 x8 机械长度而保留的后半段板材；当前 KiCad 设计在这里四层都禁铜，表面也不开阻焊窗。 |
| 斜边/倒角 | 沿插入边把 1.6 mm 板厚削成斜面，帮助插入；不是顶视图中的三角缺口。 |

## 项目规格

| 参数 | 当前目标 |
| --- | --- |
| 接口 | PCIe Gen3 x4 -> M.2 M-Key |
| 板尺寸 | 名义 99.3 mm x 38.0 mm；成品高度硬上限 38.5 mm |
| 层数 | 4 层，嘉立创国内 PCB 工艺 |
| 板厚 | 1.6 mm |
| 差分阻抗 | 85 ohm |
| 输入电源 | PCIe 插槽提供 +12 V |
| 输出电源 | RT8296AHZSP Buck，+3.3 V / 3 A |
| M.2 插座 | UMAX 91302-42-067RDM，JLC C601195 |
| 金手指 | 只有有效 x4 区域有接触铜；2026-09-09 为满足免费券条件，项目负责人决定首板不做厚度方向斜边、使用 1 µin 沉金软金并严格限制插拔次数；这不是 PCIe CEM 合规方案 |
| 目标模块 | 标准 M.2 M-Key 2280；板载孔位为 2260，通过两个 M3 NPTH 固定的外置 3D 打印件延伸到 2280 |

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
| `SPEC-PCIE-to-M.2.dxf` | PCB 机械 DXF；包含 OUTLINE、PTH、NPTH 三类几何，必须与正式 PCB 双向一致。制造钻孔仍以 KiCad 导出的 Excellon 为准。 |
| `fp-lib-table` | KiCad 本地封装库映射，注册 `libraries/Custom.pretty` 和 `libraries/Production.pretty`。 |

### 项目文档

| 文件 | 用途 |
| --- | --- |
| `README.md` | 项目简介、规格、主要器件、正式文件入口、仓库结构和维护规则。 |
| `docs/design/DESIGN.md` | 电气设计规格、机械约束、PCIe/M.2 引脚映射、供电预算和验收条件。 |
| `docs/design/LAYOUT.md` | 层叠、阻抗、差分对、回流路径、布线、DRC 和 J1/DXF 同步规则。 |
| `docs/design/EDA_INTEROPERABILITY_RULES.md` | 位号与对象命名、机械/电气对象分离、制造层表达、跨 EDA 导入和证据化放行规则。 |
| `docs/mechanical/M2_2260_TO_2280_ADAPTER.md` | 99.3 mm 板框、2260 支撑、两个 M3 孔和 2280 打印转接件的尺寸接口。 |
| `docs/production/BOM.md` | 当前正式 BOM、Buck 电源设计、封装核对、JLC/LCSC 采购策略和风险。 |
| `docs/production/PRODUCTION.md` | 嘉立创制造方案、生产就绪度、BOM/CPL、Gerber、金手指和下单前检查。 |
| `docs/production/JLC_ORDER_CHECKLIST.md` | 嘉立创实际下单参数、优惠券条件、四层 Gerber 映射、禁止替代规则和最终提交前检查。 |
| `docs/production/JLC_CN_EVIDENCE.md` | 嘉立创国内站元件/工艺证据、逐料号参数、J1 人工确认问题和首板放行边界。 |
| `docs/archive/abandoned_routes/README.md` | 已废弃层叠、旧在线 CAM 和一次性机械修改记录的索引；归档内容不得作为当前生产输入。 |
| `docs/production/POWER_VALIDATION.md` | 电源架构、理论计算、原型测试计划、实测数据和电源验证结论。 |
| `docs/verification/ELECTRICAL_SIMULATION_2026-09-03.md` | 可复现的 RT8296A 平均模型、PCIe Gen3 参数分析及不能替代的验证项目。 |
| `docs/production/ASSEMBLY_ROUTES.md` | 嘉立创 SMT 可拆工艺边与人工装配两条首板技术路线、在线检查结果和各自 PASS 条件。 |
| `docs/production/HAND_ASSEMBLY_MANUAL.md` | 可直接交给焊接人员的首板人工装配手册，包含 21 个贴装位号、定位图、极性、DNP 禁装规则和首次上电检查。 |
| `docs/tracking/OPEN_ITEMS.md` | 首板下单阻塞项与首板后量产验证关卡的单一清单。 |
| `docs/tracking/REJECTED_OPTIONS.md` | 已淘汰、替换、拒绝和未进入正式设计的历史方案及其影响。 |
| `docs/tracking/SCHEMATIC_PARITY_REVIEW.md` | 原理图/PCB 网络交叉检查、PCB-only 对象和元数据差异记录。 |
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
| `simulation/` | 电源平均模型和 PCIe 参数分析生成的 CSV、JSON、SVG；由 `tools/` 中脚本重新生成，仅本地保留。 |
| `tools/` | 修改、布线、审计、BOM/CPL 生成、预览和机械同步校验脚本。 |

## 当前文件归属

### 当前权威来源

- 当前可编辑设计以 `PCIe_to_M2.kicad_sch` 和 `PCIe_to_M2.kicad_pcb` 为准。
- 设计意图和约束以 `docs/design/DESIGN.md`、`docs/design/LAYOUT.md`、`docs/production/BOM.md`、`docs/production/PRODUCTION.md` 和 `docs/tracking/OPEN_ITEMS.md` 为准。
- `libraries/` 中的封装变更必须同步检查 `fp-lib-table`、原理图/PCB 引用以及 BOM/CPL。
- 审查目录中的历史或实验文件不能替代正式 KiCad 设计或项目文档。

## 当前总体结论

当前项目已完成本机能够自动证明的设计与交叉检查。2026-08-30 机械更新后，正式板为 `99.3 x 38 mm`，H3 为 2260 接地支撑孔，H4/H5 为打印转接件使用的 Ø3.4 mm M3 NPTH；当前设计的 DRC 为 0、未连接焊盘为 0，原理图/PCB 网络、外部引脚映射、板框/DXF、J1 dummy 和 J2 朝向均通过。在线任务 `DFMP2608300272` 绑定 SHA-256 `5c20fbf...e08397`，只作为旧 1080 Gerber 的历史证据；3313 走线更新后必须生成新 Gerber 并取得新的在线 DFM 结果。

- **首板下单阻塞项：**旧 JLC CAM/DFM 结果已因 3313 走线更新失效；2026-09-08 已选择只制 PCB 后人工/本地装配（路线 B），不使用嘉立创 SMT 或嘉立创钢网。仍需锁定人工装配 BOM、设备/方法和上电前检查，并在订单中上传最新 Gerber、指定 L1-L4 层序、锁定层叠/铜厚/85 ohm/不倒角/1 µin 沉金、应用优惠券和完成最终参数复核。
- **量产放行关卡，不阻塞首板下单：**卡边厚度筛选、RT8296A 电源/温升验证、J2 配合、LED 行为、目标 MT7916 实卡功能和 PCIe Gen3 x4 链路实测。
- 已选路线 B 不要求嘉立创服务器端 BOM/CPL 预览；当前 BOM 和本地交叉检查仍必须锁定，人工装配方法尚需闭环。
- 4 层 `JLC04161H-3313` 与 85 ohm 几何已由嘉立创官方计算器复算；下单时必须选择完全相同的层叠、铜厚和阻抗控制，不能自动替换。`JLC04161H-1080` 已不再支持免费打样。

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

`outputs/` 中只保存本地生成结果，整个目录不提交 Git。正式阻抗要求保存在 `docs/production/IMPEDANCE_REQUIREMENTS.md`，不再依赖工作簿生成脚本。`simulation/` 中同样只保存本地生成结果；仿真脚本和可读结论分别保存在 `tools/` 与 `docs/verification/`，需要提交 Git。

## 生成物和工作流

- `audit/`、`bom/`、`fabrication/`、`outputs/`、`review/` 和 `simulation/` 中的内容由工具或审查流程生成。
- 修改正式设计后，应按相关文档和 `tools/` 脚本重新生成这些本地产物。
- 在线 DFM 下载的 JSON/ZIP 只作为本地缓存，不得用 `git add -f` 绕过忽略规则；Git 中只固化任务编号、输入包哈希、结论、关键数值和必要的可读截图。
- 在安装了 KiCad 的机器上，运行 `python3 tools/generate_manufacturing_preview.py` 可先执行全部发布检查，再生成制造预览包；`MANIFEST.json` 会哈希原理图、PCB、DXF、正式文档、生产封装、验证工具、BOM/CPL 和制造输出，防止不同版本被误拼在一起。
- `PCIe_to_M2.drc.rpt` 和 `PCIe_to_M2.erc.rpt` 是检查快照，不能替代重新运行 DRC/ERC。
- `.git/` 等版本控制元数据和 `.DS_Store` 等操作系统元数据不属于项目交付内容。

## 文档维护规则

当发生以下变更时，必须在同一次变更中更新本 README：

- 根目录或一级目录新增、删除、重命名，或目录职责发生变化。
- 正式源文件、候选文件、历史文件和生成物之间的归属发生变化。
- 文档、封装库、工具脚本或生成目录的路径发生变化。
- 工具链改变了 `audit/`、`bom/`、`fabrication/`、`outputs/`、`review/` 或 `simulation/` 的职责。
- 新增可由正式设计和工具重新生成的报告、预览、缓存、备份或会话状态文件。
- 日期命名的候选、审查和生成物保留本地历史版本；除非目录职责改变，否则不需要因单个生成物增删而修改本 README。

更新后确认：

1. 实际存在的一级目录都有对应说明。
2. 实际存在的项目文件都有对应说明。
3. README 中的路径与工程、脚本和 `fp-lib-table` 一致。
4. 当前正式文件与实际 KiCad 工程状态一致。
