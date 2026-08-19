# 未完成事项

本文件是 JLCPCB 下单前未完成工作的唯一检查清单。详细电源验证维护在 `../production/POWER_VALIDATION.md`；已拒绝和替换的历史选项维护在 `REJECTED_OPTIONS.md`；一致性（parity）证据维护在 `SCHEMATIC_PARITY_REVIEW.md`。

## 当前状态

- 原理图 ERC：日期为 2026-08-18 的本地 `PCIe_to_M2.erc.rpt` 报告显示，在项目 ERC 规则下有 `0` 个错误和 `0` 个警告。
- PCB DRC：日期为 2026-08-18 的本地 `PCIe_to_M2.drc.rpt` 报告显示，在项目 DRC 规则下有 `0` 个几何/间距违规、`0` 个未连接焊盘和 `0` 个封装错误。该报告针对正式 PCB 生成；由于当前环境没有 KiCad CLI，未在当前环境中独立重新运行。
- 当前完整板级 BOM/CPL 文件已从正式 PCB 在 `bom/jlc_preview_current/` 下重新生成。`tools/generate_jlc_bom_cpl.py` 对照原理图和 PCB 交叉检查 21 个装配位号，确认每个 C-number 均存在，并报告 PASS。在线 JLCPCB Standard-PCBA 预览接受全部 14 条合并 BOM 行和全部 21 个贴装位置。
- 总体结论：仅适合进行 JLCPCB 可制造性可行性审查；尚未放行直接下单。
- 已记录的 `--schematic-parity` 结果包含 180 个警告：145 个 `net_conflict`、22 个 `footprint_symbol_field_mismatch`、12 个 `footprint_symbol_mismatch` 和 1 个 `extra_footprint`。在关键网络人工审查和书面豁免完成前，不能清除这组警告。
- 按用户要求移除了可选的左上和右上 3 mm 板安装孔；H3 仍作为 M.2 模块支架。

## 下单阻塞项

| 区域 | 项目 | 状态 | 下一步行动 |
| --- | --- | --- | --- |
| JLC BOM/CPL | 上传并审查当前 BOM/CPL | 嘉立创已接受 | 已记录的预览接受 14 条 BOM 行/21 个贴装位置。任何 BOM、封装、位置或旋转发生变化后重新运行。 |
| J2 M.2 插座 | 确认 `C601195` 的生产匹配性 | 嘉立创已接受；待原型实测 | 已记录的预览接受 UMAX `91302-42-067RDM`、顶层、旋转 `90`；1 脚标记和开口方向与本地 UMAX 图纸及 2280 支架一致。首件时验证实际装配配合。 |
| J1 PCIe 金手指 | 确认 JLCDFM/金手指接受情况 | 待人工确认 | 对本板尺寸的 x8 机械（mechanical）/ x4 有效（active）金手指、虚拟无铜跨度（dummy no-copper span）以及倒角运行 Gerber/JLCDFM，或询问 JLC 支持。 |
| J1/DXF 几何 | 保持 KiCad 与 DXF 同步 | 设计已完成 | `SPEC-PCIE-to-M.2.dxf` 已从正式 `Edge.Cuts` 重新生成；通过 `tools/verify_outline_sync.py` 的双向实体匹配、闭合性和 `110 x 38 mm` 边界检查。任何外形变化后重新运行。 |
| 降压（Buck）参数 | 在原型中验证 RT8296A 参数 | 待原型实测 | Richtek 3.3 V 参考参数为 `RFB1=75k`、`RFB2=24k`、`RCOMP1=13k`、`CCOMP1=3.3nF`、`CBOOT1=100nF`、`CSS1=100nF`、`REN1=100k`；结合最终布局和原型负载测试确认输出及稳定性。 |
| 降压（Buck）热性能 | 检查 RT8296A 热裕量 | 待原型实测 | 确认裸露焊盘（exposed pad）铜箔、散热过孔（thermal vias）/铜面积以及 3A 负载下的温度预期。 |
| 受控阻抗（Controlled impedance） | 已导入九组差分对；已选定 JLCPCB `JLC04161H-1080` 供审查 | 待人工确认 | 确认最终下单层叠，然后针对锁定的铜箔运行最终长度匹配（pair-length）、偏差（skew）和过孔数量（via-count）报告。 |
| 内层平面连续性 | 相邻平面自动筛查通过 | 设计已完成 | `tools/audit_reference_continuity.py` 对全部 F.Cu/In1 和 B.Cu/In2 PCIe 参考走廊报告 PASS，且无发现。任何铜箔变化后重新运行。 |
| 最终 Gerber | 当前本地预览包已重新生成 | 待人工确认 | LED 极性修正后已重新生成 Gerber/钻孔文件。在 J1 金手指/倒角接受和最终 BOM/CPL 审查解决前，将其视为本地预览。 |

## P0 原理图一致性（Schematic-Parity）审查

已记录的 `--schematic-parity` 结果包含 180 个警告：

| 警告类别 | 数量 | 必要处理 |
| --- | ---: | --- |
| `net_conflict` | 145 | 对 `/GND` 与 `GND` 等层级名称差异进行分类；人工审查所有关键网络。 |
| `footprint_symbol_field_mismatch` | 22 | 核实 JLC 字段或显示字段是否存在差异，不得盲目修改正式设计。 |
| `footprint_symbol_mismatch` | 12 | 对照两个源文件审查 J1、J2、U1、电源器件以及每一个关键 PCIe/REFCLK 元件。 |
| `extra_footprint` | 1 | 确认 H3 的机械状态，以及该封装是否有意位于原理图 BOM 之外。 |

必须审查的关键网络：J1、J2、U1、全部 PCIe 通道、REFCLK、`PERST#`、`PEWAKE#`、`CLKREQ#`、`PEDET`、`PRSNT#`、`+12V`、`+3V3`、`GND`、`RFB1/RFB2`、`RCOMP1/CCOMP1`、`CBOOT1` 和 `CSS1`。

每个有意保留的差异都必须有具体豁免记录，记录差异、证据、影响和审查者决定。仅使用通用 ignore 不够。

## P0 JLCPCB 制造审查

- 在公开证据或明确的人工确认解决板尺寸、斜边/倒角、硬金/ENIG、x8 机械长度、有效 x4 金手指以及虚拟 x4 无铜/阻焊/电镀行为之前，J1 仍处于阻塞状态。
- 如果公开材料不足，使用 `../production/PRODUCTION.md` 中的支持问题并请求人工处理，不要将该事项标记为已清除。
- 除非人工已完成联系并记录回复，否则不得声称已经联系 JLCPCB。

## P1 原型验证

- 完成 `../production/POWER_VALIDATION.md`：启动、无负载、0.5 A、1 A、2 A、3 A、纹波、负载阶跃、U1/L1 温度、电压降和持续负载测试。
- 确认所有关键元件图纸、焊盘图形、直流偏压（DC-bias）行为、饱和电流、DCR、热行为、扩展库（extension-library）状态和装配条件。
- 在任何下单前立即重新运行当前 BOM/CPL 和 JLCPCB 预览。

## 仍需精确 JLC 料号的 BOM 项目

原理图和重新生成的本地 BOM 已为全部 21 个已贴装配件分配精确的 C-number。在线 JLC 预览接受了库存、装配类别、封装匹配和顶层贴装。`DACT1` 极性已修正，目前在 CPL 中为 180 度。任何原理图、封装或贴装位置发生变化后，重新运行 `python3 tools/generate_jlc_bom_cpl.py` 和在线预览。

## 需持续显式关注的设计风险

- 必须检查精确的 M-key MT7916 模块的长度、净空（keep-clear）、安装方式，以及是否需要 USB 等非 PCIe 信号用于蓝牙（Bluetooth）或管理。
- 项目仍有意排除 USB、蓝牙边带（Bluetooth sideband）、SMBus 管理（SMBus management）、重定时驱动器（redriver）/重定时器（retimer）、Gen4 和 Gen5。
- JLCPCB 倒角/金手指规则可能要求支持审批或拼板，因为该板不是普通的大型 PCIe 卡。
- 当前文件的 JLC 网页预览接受已完成；首件机械配合和电气负载测试仍属必要工作。

## 走线可行性审计（2026-08-14）

- 使用仅包含 `F.Cu` 和 `B.Cu` 信号层的临时 Specctra/Freerouting 运行；两个内层保留为完整 GND 参考平面。该运行在项目文件之外完成。
- 板级几何可以容纳 x4 数据通道（data lanes）、REFCLK、电源和本地控制网络，无需改变锁定的板高。一次历史 TX/REFCLK 实验将完整的 J2/2280 安装组向右移动 3.0 mm；该位置未写入正式 PCB。
- 最佳普通自动布线（autoroute）仍根据规则集不同而留下未完成的 `PERST#`、`PEWAKE#`、一个 `PER0_P` 连接以及若干 GND/电源连接。
- 普通自动布线器（autorouter）无法保持 PCIe P/N 耦合、对间距、匹配对过孔或有用的偏差（skew）限制。其输出已被拒绝，未导入 `PCIe_to_M2.kicad_pcb`。
- 最终走线必须对全部四组 TX 对、全部四组 RX 对和 REFCLK 使用成对的交互式/手动走线，然后进行长度匹配/偏差（pair-length/skew）审查和 DRC。
- 一次历史手动走线实验使用 `0.145 mm` 走线和 `0.127 mm` 长距离铜间隙，将全部四组 RX 对，即从 `PER0_P/N` 到 `PER3_P/N`，从 J2 连接至 J1。该实验单独运行时未增加短路、间距、板边、跨线、孔间距或差分间隙 DRC 违规；它不是生产输入。
- 清除 J2 的下方外壳焊盘（shell pad）后，`PER2/3` 仍位于 F.Cu。`PER0/1` 使用匹配的 F.Cu/B.Cu 转层，并保持在 B.Cu 上直至刚好到达 J1 金手指上方，从而避开与下方两条 RX 走线的交叉。
- 本地 45 度调校后的历史铜长审计：按报告精度，`PER0` P/N 偏差（skew）为 `0.000 mm`，`PER1` 为 `0.093 mm`，`PER2` 为 `0.000 mm`，`PER3` 为 `0.001 mm`。最终接受仍要求针对锁定铜箔的完整板级长度/偏差报告。
- 一次历史联合 TX/REFCLK 实验连接了 `PET0/1/2/3_P/N` 和 `REFCLK_P/N`，单独运行时没有短路、间距、跨线、孔间距或板边 DRC 违规。报告中的唯一七项是现有本地封装库警告。
- 历史 TX/REFCLK 实验让 `PET3` 位于 B.Cu，并为 REFCLK 和 `PET0/1/2` 使用对称、交错的 F.Cu/B.Cu 转层，以解决 J2 到 J1 的反向走线顺序，且没有使用任一 GND 平面作为信号层。
- 按报告精度，历史 TX/REFCLK P/N 铜长偏差：REFCLK 为 `0.000 mm`，`PET0/1/2` 各为 `0.081 mm`，`PET3` 为 `0.000 mm`。REFCLK 和 `PET0/1/2` 每根导体使用三个通孔；`PET3` 使用一个。
- 干净的审查图位于 `audit/routing_preview_2026-08-17/tx_all/`。这些图有意只显示铜箔和板外形，不显示布局预览中使用的讨论注释。
- 已验证的 RX 和 TX/REFCLK 走线由 `tools/route_high_speed_pairs.py` 在正式 PCB 之外生成，目前有意尚未导入。
- 历史 RX 走线在本地平移以跟随 J2 的 3.0 mm 移位，单独看几何仍然干净；其报告仅包含相同的七项封装库警告。
- 首次九对合并被拒绝：产生 `59` 个真实走线违规以及七项封装库警告。冲突是结构性的：现有 `PER0/1` B.Cu 主干与 TX B.Cu 引出线相交，而 `PER2/3` F.Cu 主干与 TX F.Cu 重排走廊重叠。
- 记录了第二种四层合并架构，使用专用的 `RX_COMBINED` 生成器，而不是叠加旧的独立 RX 走线。该架构将四组 RX 对全部嵌套在 J2 下方的 F.Cu 上，随后按反向顺序切换到 B.Cu，并按 J1 目标排列长 B.Cu 通道。该实验单独运行时增加了 `0` 个真实几何 DRC 违规；它不能替代正式 PCB 结果。
- 记录的合并走线 RX 铜长偏差：`PER0` 为 `0.028 mm`，`PER1` 为 `0.010 mm`，`PER2` 为 `0.019 mm`，`PER3` 为 `0.011 mm`。TX/REFCLK 仍为 REFCLK `0.000 mm`、`PET0/1/2` `0.081 mm`、`PET3` `0.000 mm`。
- RX B.Cu 过孔到差分对的渐缩段（taper）使用 `0.100 mm` 走线进行短距离本地扇出（fanout）；长距离耦合走线使用 `0.123 mm`。JLCPCB 公布的能力接受 1 oz 铜的 0.10/0.10 mm 以及多层板的 0.09/0.09 mm，因此这在制造上可行，但有意限制在短引出段。
- 同一历史实验将 `COUT1/COUT2` 移至上方降压（buck）区域的 `(14.0, 3.0)` 和 `(18.0, 3.0)` mm。该布局变化后 TX/REFCLK 仍保持几何干净。这些仅为历史坐标；正式 PCB 未改变。
- 第二次机械实验将完整 M.2 组向右移动 12.0 mm，并仅将右边缘延长 9.0 mm。该实验被拒绝，因为在加入 RX 之前，单独的 TX/REFCLK 已产生 `23` 个真实走线违规；增加板长没有解决 J2 对顺序和过孔走廊问题。生成器已恢复到经过验证的 3.0 mm 移位和未延长外形。
- 干净的九对走线已导入 `PCIe_to_M2.kicad_pcb`。两个内层 GND 平面和前八个高速回流过孔均已填充，并通过 DRC。
- `ACT_LED_A`、`BS`、`SS` 和 `EN` 现已走线。一次试走线显示 `FB`、`COMP` 和 `COMP_RC` 会与当前小型无源器件布局相交，因此该试走线被拒绝，未强行写入正式板。
- 引脚兼容的 RT8296A 反馈/补偿无源器件保留了已走线的 `FB`、`COMP`、`COMP_RC`、`SW`、本地 +12 V/+3.3 V 和本地 GND 拓扑。M.2 3.3 V 电源轨向右移动 1.0 mm，以保留边带扇出（sideband breakout）空间。
- M.2 接地扇出（fanout）现在使用带两个平面过孔的中心 F.Cu 接地总线。J1 接地触点使用本地 F/B 接地覆铜，并连接到现有接地缝合过孔（stitching vias）。PCIe 插槽 3.3 V 触点在本地连接，但仍与降压（buck）生成的 M.2 3.3 V 电源轨隔离。
- 主 PCIe 12 V、M.2 3.3 V 以及 DAS/DSS# 活动信号（activity）走线已存在。`RPEDET1` 已移至 J2 69 脚旁边，现在使用两条短顶层连接。
- 移除可选 H1 安装孔后，`REN1` 被移入释放出的左上区域。其 +12 V 供电使用安静的左侧边界，EN 使用底层上边缘路径；所有降压本地（buck-local）网络现在均已连接且无几何违规。
- `PERST#` 和 `PEWAKE#` 现在共享位于 F.Cu 高速主干下方的狭窄 `In1.Cu` 走廊，在 REFCLK 调校弯折前下降，然后返回各自原生的 J1 侧。自动相邻平面筛查对两个网络均无发现。边带（sideband）间距清理后，在 `(52.5, 28.5)` 处新增的 GND 接地缝合过孔（stitching）重新连接了左侧 J1 边缘覆铜凸瓣。
- `PRSNT#` 现在绕过高速束线：F.Cu 在左侧板凹口上方跨越，位于 `x=27.6 mm` 的短 `In1.Cu` 下行保持在长 F.Cu 主干左侧，B.Cu 使用空闲的 `y=18 mm` 走廊，然后从 J1 扇出（fanout）右侧返回。
- 走线完成结果：正式 DRC 报告记录违规数为 `0`、未连接项为 `0`。相邻平面连续性/回流路径审计记录为通过；当前环境未安装 KiCad CLI，以上未在本次审查中独立重跑。剩余发布工作是一致性（parity）审查、J1 制造确认、元件文档和原型验证。
- 自动相邻平面审计存储在 `audit/REFERENCE_PLANE_CONTINUITY_AUDIT_2026-08-18.md`，目前通过且无发现。DAS/DSS# 及其 3.3 V LED 分支使用经过筛查的边界路径。12 V 主干使用由 `tools/search_12v_inner_route.py` 生成的双内层、带参考平面间隙的走线；宽度为 0.8 mm，长度约 123.27 mm，并增加三个层转换。按估计的 0.92 A 12 V 输入电流，一阶铜损约为 0.064 W，压降约为 0.070 V。任何铜箔变化后重新运行 DRC 和相邻平面审计。
- 保留四层方向。除非后续电源/GND 完成工作发现新的、已记录的阻碍，否则当前高速几何不再需要六层备选方案。

## 最终行动清单

1. 获取 JLC 对 x8 机械 / x4 有效金手指以及板尺寸/倒角限制的明确制造接受确认。
2. 上传或发送 `fabrication/jlcdfm_preview_2026-08-18/` 下的预览包，以获取 J1 可制造性反馈。
3. 完成 `SCHEMATIC_PARITY_REVIEW.md` 关键网络审查，并为有意保留的差异编写具体豁免。
4. 任何 J1/`Edge.Cuts` 变化后保持 `SPEC-PCIE-to-M.2.dxf` 同步；当前双向检查记录为通过。
5. 根据当前供应商/JLC 设计数据确认 J1、J2、U1、L1、CIN/COUT 以及所有关键电容的焊盘图形。
6. 在下单前立即重新运行 BOM/CPL 库存、扩展库（extension-library）和贴装审查。
7. 完成 `../production/POWER_VALIDATION.md` 中关于启动、纹波、瞬态、热性能、电压降和持续负载的测试。
8. 制作小批首件并验证 J2 配合、3.3 V 行为、LED 行为、PCIe 链路宽度/速率以及模块持续负载。
9. 确认精确的 M-Key MT7916 卡引脚定义（pinout）、卡长度、固定方式以及是否需要不支持的接口。
10. 文档和原型关卡完成后，重新生成 Gerber、钻孔文件、BOM/CPL 和阻抗/制造说明，然后运行 JLCPCB/JLCDFM 上传检查。

## 最近已清除事项

- 项目记录显示已完成在线 JLCPCB PCB/PCBA 流程并到达最终报价页面，但未保存至购物车：4 层叠层映射、ENIG/金手指、受控阻抗、顶层装配、14 条 BOM 行和 21 个贴装位置均已接受。2026-08-18 观察到的五片板报价为 USD 179.21；这不是当前价格或下单保证。
- 项目记录显示 J2 为 `C601195`、顶层/90 度，1 脚和插入方向与 UMAX 图纸及 2280 支架一致；实际插入配合仍待首件验证。
- 项目记录显示通过将 LED 旋转 180 度并使 1 脚/阴极对齐 `DAS_DSS#`，修正了 `DACT1` 极性；重新生成的 CPL 报告 `DACT1` 为 Top/180 度，且 DRC 仍然干净。
- 已根据当前 PCB 位置重新生成正式的整板 JLC BOM/CPL。确定性本地检查报告 21/21 个装配位号、没有缺失 C-number、原理图/BOM 一致，以及 J2 为带 `C601195` 的 Top/90 度；目前仅剩服务器端 JLC 预览和实际插入方向确认。
- 已将旧的 12 V 参考平面跨越替换为通过 DRC 的双内层走线。正式相邻平面审计目前通过且无发现。
- 已将深的 REFCLK_P 三角形长度调校绕行替换为四个浅的、直边 45 度梯形凸起。按报告精度，REFCLK 铜长不变，DRC/参考平面结果不变。
- 已将 DAS/DSS# 移至顶部/左侧边界走线，并将 3.3 V 活动指示灯（activity LED）供电移出 B.Cu PCIe 参考走廊。两者均通过 DRC，且不出现在相邻平面审计中；发现数从 46 降至 24。
- 已完成 `PERST#`、`PEWAKE#` 和 `PRSNT#`；正式 PCB 现在达到 `0` 个 DRC 违规和 `0` 个未连接项。
- 已移除可选的 H1/H2 上方板安装孔，同时保留接地的 H3 M.2 支架；PCB 仍有 `0` 个几何违规。
- 已将 `SPEC-PCIE-to-M.2.dxf` 与正式 KiCad `Edge.Cuts` 同步。DXF 现在仅包含外形；对于全部 28 条线和 5 条弧，PCB-to-DXF 及 DXF-to-PCB 几何检查均通过。
- KiCad PCB 可以加载；无效的实验走线已移除。在正式走线完成前，历史上的干净走线基线有 `0` 个几何违规和 `107` 个预期未连接项；这不是当前 PCB 状态。
- KiCad 原理图可以加载，且 ERC 运行干净。
- 在线 JLC 预览发现 AX3484ESA/C211632 缺货；U1 已改为引脚兼容的 RT8296AHZSP/C259730，恢复 Richtek 参考的 `75k/24k` 分压器和 `13k/3.3nF` 补偿网络。
- 已移除无效的顶层 KiCad `design_rules` 和 `net_tie` 块。
- BOM/CPL 位号名称已规范化为 JLC 友好的名称，例如 `CBOOT1`、`DACT1`、`RACT1` 和 `RPEDET1`。
