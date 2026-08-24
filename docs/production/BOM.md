# PCIe x4 转 M.2 M-Key — 物料清单与电源设计

本文是当前正式 BOM，也是首版原型器件、电源和采购方向的权威记录。本文不是量产发布版本。最终上传 BOM/CPL 时，必须重新核对库存、装配类别、替代料、封装和价格。详细电源验证记录在 `POWER_VALIDATION.md`；已拒绝或替换的选项记录在 `../tracking/REJECTED_OPTIONS.md`。

当前器件状态词汇仅限于：`已锁定`、`待资料确认`、`待人工确认`、`待原型实测`、`已淘汰` 和 `已替换`。只有在嘉立创国内料号、国内详情页/所链接图纸、PCB 封装、BOM、CPL 和在线预览全部一致时，器件才可标记为 `已锁定`。不要用“候选”状态掩盖未完成的检查。逐料号证据见 `JLC_CN_EVIDENCE.md`。

## 1. 器件汇总表

| 参考标识（Ref） | 值 / 功能 | 制造商 | 制造商料号（MPN） | JLC / LCSC 料号 | 封装 | 状态 |
| --- | --- | --- | --- | --- | --- | --- |
| `J1` | PCIe x8 机械（mechanical）长度 / x4 有效（active）板边 | — | — | — | PCB 本地修改的 `Connector_PCBEdge:BUS_PCIexpress_x4` 有效焊盘，带 x8 机械外形和无铜虚拟（dummy）跨度 | `待人工确认`（设计工作已完成；金手指、倒角和虚拟跨度制造条件待确认） |
| `J2` | M.2 M-Key 插座，67P、0.5 mm 间距、直角 SMT、4.2 mm | UMAX | `91302-42-067RDM` | `C601195` | `Production:UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195` | `待人工确认`（设计工作已完成；嘉立创预览已接受；实际插入方向和首件机械配合待确认） |
| `U1` | 4.5–23 V 输入、3 A 同步降压、SOP-8 裸露焊盘、340 kHz | Richtek | `RT8296AHZSP` | `C259730` | SOP-8-EP | `待原型实测`（国内目录已核验；当前 BOM/CPL 在线匹配、热性能、启动和满载稳定性待验证） |
| `L1` | `10 uH` 功率电感，额定/饱和 4 A / 5 A，68 mΩ，模压，最大 7.4×6.6×3.0 mm | CENKER | `CKST0603-10uH/M` | `C3002639` | `Production:L_CKST0603_7p4x6p6_JLC_C3002639` | `待原型实测`（国内详情页及所链接图纸已核验；正式焊盘已修正；温升和饱和裕量待实测） |
| `CIN1`, `CIN2` | `10 uF / 50 V` 输入电容，1206，X7R | CCTC | `TCC1206X7R106K500HT` | `C5449000` | 1206 | `待原型实测`（国内目录已核验；直流偏压后的有效容量和输入纹波能力待验证） |
| `COUT1`, `COUT2` | `22 uF` 输出电容，0805，16 V，X5R | TDK | `C2012X5R1C226KT000E` | `C76637` | 0805 | `待原型实测`（国内目录、器件尺寸和标准 0805 封装已核验；直流偏压后有效容量和瞬态余量待验证） |
| `CBOOT1` | `100 nF` 自举电容，0603，50 V，X7R | CCTC | `TCC0603X7R104K500CT` | `C282519` | 0603 | `待原型实测`（设计工作已完成；嘉立创已接受；启动和稳定性待验证） |
| `CSS1` | `0.1 uF` 软启动电容，0603，50 V，X7R | CCTC | `TCC0603X7R104K500CT` | `C282519` | 0603 | `待原型实测`（设计工作已完成；嘉立创已接受；软启动待验证） |
| `CCOMP1` | `3.3 nF` 补偿电容，0603，50 V，X7R | Samsung | `CL10B332KB8NNNC` | `C1613` | 0603 | `待原型实测`（设计值已由资料确认；嘉立创最终预览和原型稳定性待验证） |
| `CP` | DNP / 开路 | — | — | — | 0603 占位封装 | `待原型实测`（未装配；只有稳定性验证明确需要时才重新评估） |
| `RFB1` | `75 kOhm` 反馈上拉，0603，1% | UNI-ROYAL | `0603WAF7502T5E` | `C23242` | 0603 | `已锁定`（国内目录、原理图、PCB、BOM 和网络一致性检查均匹配；库存仍须下单时复核） |
| `RFB2` | `24 kOhm` 反馈下拉，0603，1% | UNI-ROYAL | `0603WAF2402T5E` | `C23352` | 0603 | `已锁定`（国内目录、原理图、PCB、BOM 和网络一致性检查均匹配；库存仍须下单时复核） |
| `RCOMP1` | `13 kOhm` 补偿电阻，0603，1% | UNI-ROYAL | `0603WAF1302T5E` | `C22797` | 0603 | `待原型实测`（设计值已由资料确认；嘉立创最终预览和原型稳定性待验证） |
| `REN1` | `100 kOhm` 使能上拉，0603，1% | UNI-ROYAL | `0603WAF1003T5E` | `C25803` | 0603 | `待原型实测`（设计工作已完成；嘉立创最终预览和原型启动待验证） |
| `RACT1` | 活动指示灯电阻，`2.2 kOhm`，0603 | UNI-ROYAL | `0603WAF2201T5E` | `C4190` | 0603 | `待原型实测`（设计工作已完成；原型亮度和活动信号待验证） |
| `RPEDET1` | PEDET 上拉，`4.7 kOhm`，0603 | UNI-ROYAL | `0603WAF4701T5E` | `C23162` | 0603 | `已锁定`（国内目录、原理图、PCB、BOM 和网络一致性检查均匹配） |
| `DACT1` | 绿色活动指示灯，0603 | NationStar | `NCD0603G1` | `C84267` | 0603 | `待原型实测`（嘉立创已接受；CPL 已记录 Top/180°；原型亮度待验证） |
| `C_M2_1`, `C_M2_2` | M.2 大容量去耦，`22 uF / 16 V` | TDK | `C2012X5R1C226KT000E` | `C76637` | 0805 | `待原型实测`（嘉立创已接受；原型电源纹波、瞬态和直流偏压待验证） |
| `C_M2_3`, `C_M2_4` | M.2 高频去耦，`100 nF / 50 V` | CCTC | `TCC0603X7R104K500CT` | `C282519` | 0603 | `待原型实测`（嘉立创已接受；原型电源噪声和装配待验证） |

### 当前器件保留规则

首版设计保留完整电源网络，不为减少贴片数量而删除电阻或电容。必须保留并复核：

- `CIN1/CIN2`；
- `COUT1/COUT2`；
- `C_M2_1` 到 `C_M2_4`；
- `CBOOT1`、`CSS1`、`CCOMP1`；
- `RFB1/RFB2`、`RCOMP1`、`REN1`、`RPEDET1`；
- `RACT1/DACT1`。

任何修改这些器件的提案都必须先说明对 PCB、原理图、BOM、CPL、电源稳定性和生产资料的影响，并得到明确授权。

### 原理图计划：符号到封装映射

| 参考标识（Ref） | KiCad 符号 | 封装库引用 |
| --- | --- | --- |
| `J1` | PCIe x8 机械（mechanical）/ x4 有效（active）板边 | 原理图使用 x4 有效焊盘（active pads）；PCB 使用本地修改的板边封装（edge footprint），具有 x8 机械外形和无铜虚拟跨度（dummy span） |
| `J2` | M.2 M-key | `Production:UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195` |
| `U1` | RT8296AHZSP | SOP-8 裸露焊盘（exposed pad）；引脚 1=BOOT、2=VIN、3=SW、4/9=GND、5=FB、6=COMP、7=EN、8=SS |
| `L1` | 10 uH | `Production:L_CKST0603_7p4x6p6_JLC_C3002639`；国内图纸推荐焊盘中心距 6.05 mm、单焊盘 2.35×3.5 mm |
| `CIN1`, `CIN2` | 10 uF / 50 V | 1206 陶瓷（ceramic） |
| `COUT1`, `COUT2` | 22 uF | 0805 陶瓷（ceramic） |
| `CBOOT1`, `CSS1`, `CCOMP1`, `CP` | 100 nF / 100 nF / 3.3 nF / DNP | 0603 陶瓷（ceramic） |
| `RFB1`, `RFB2`, `RCOMP1`, `REN1`, `RACT1` | 电阻 | 0603 |
| `DACT1` | 发光二极管（LED） | `LED_SMD:LED_0603_1608Metric` |
| `C_M2_1`, `C_M2_2` | 22 uF / 16 V | `Capacitor_SMD:C_0805_2012Metric` |
| `C_M2_3`, `C_M2_4` | 100 nF / 50 V | `Capacitor_SMD:C_0603_1608Metric` |

## 2. 降压稳压器 - RT8296AHZSP / C259730

### 2.1 选型

- **制造商：** Richtek
- **料号：** `RT8296AHZSP`
- **嘉立创料号：** `C259730`
- **封装：** SOP-8 裸露焊盘（exposed pad）
- **关键规格：** 4.5 V 至 23 V 输入，3 A 同步降压（synchronous step-down），典型开关频率 340 kHz
- **采购：** 嘉立创国内 SMT 元件库扩展库器件。2026-08-24 国内详情页重新核验了型号、封装和参数；库存不是下单保证。
- **数据手册（datasheet）：** `datasheets/richtek/RT8296A_DS8296A-07.pdf`
- **嘉立创国内页面：** https://www.jlc-smt.com/lcsc/detail/C259730.html

### 2.2 选择该器件的原因

- 具有 JLCPCB 原生器件（JLCPCB-native）路径，并有项目记录的装配库存观察。
- 3 A / 340 kHz 同步降压，采用 SOP-8 裸露焊盘封装。
- 3 A 可减小功率级（power stage）尺寸、发热、电感电流要求和输出电容负担。
- 已确认引脚排列与现有 U1 评审封装（review footprint）兼容。
- 这更符合紧凑型参考适配器布局，同时避开本项目有意排除的外露大型大容量电容（bulk capacitor）。

### 2.3 引脚排列

| 引脚（Pin） | 名称 | 网络 / 功能 |
| --- | --- | --- |
| 1 | `BOOT` | 连接到 `SW` 的自举电容（bootstrap capacitor） |
| 2 | `VIN` | `+12V` 输入 |
| 3 | `SW` | 连接到电感的开关节点（switching node） |
| 4 | `GND` | 地 |
| 5 | `FB` | 反馈分压器 |
| 6 | `COMP` | 补偿网络 |
| 7 | `EN` | 使能上拉/控制 |
| 8 | `SS` | 软启动电容 |
| EP | `GND` | 裸露焊盘连接到地铜和散热过孔（thermal vias） |

### 2.4 范围限制

3 A 目标是精简的首版原型目标。预期的 M.2 MT7916 方向约为最大 9 W、推荐 3 A、最低 2.5 A。在 9 W / 3.3 V 下，预期电流约为 2.73 A，因此 3 A 的 RT8296AHZSP 是紧凑且合理的首版原型选择，但余量有限。

在获得生产可信度之前，必须完成满载 Wi-Fi 发射测试、启动测试和稳压器热检查。如果后续测试显示在 SSD 写入突发或 MT7916 发射负载下出现掉压复位（brownout）、运行过热或不稳定，应重新评估 RT8296A 数值、布局、散热铜、模块选型或运行假设。

## 3. 电源级设计

### 3.1 当前原型数值

设计目标：`VIN = 12 V`（PCIe 插槽）、`VOUT = 3.3 V`、`IOUT = 3 A`、`fSW = 340 kHz`、`L = 10 uH`。

| 参考标识（Ref） | 首轮值 | 备注 |
| --- | --- | --- |
| `L1` | `10 uH` | 屏蔽型；饱和电流应明显高于峰值电流。优先选择饱和电流 ≥4.5 A 的器件以留出余量。优先选择较低 DCR。 |
| `CIN1`, `CIN2` | 每个 `10 uF / 50 V` | 陶瓷（ceramic），靠近 IN/GND |
| `COUT1`, `COUT2` | 每个 `22 uF` | 陶瓷（ceramic）；电压、封装和直流偏压（DC bias）必须验证 |
| `RFB1` | `75 kOhm` | 来自 Richtek 3.3 V/3 A 参考电路（reference circuit）的上方反馈电阻。 |
| `RFB2` | `24 kOhm` | 下方反馈电阻；结合典型 0.8 V 参考值（reference），目标为 3.3 V。 |
| `RCOMP1` | `13 kOhm` | RT8296A 数据手册（datasheet）的 3.3 V 应用值（application value）。 |
| `CCOMP1` | `3.3 nF` | RT8296A 数据手册（datasheet）的 3.3 V 补偿值（compensation value）。 |
| `CP` | DNP / 开路 | 可选的 COMP-to-GND 电容 |
| `CBOOT1` | `100 nF` | 来自 Richtek 参考电路（reference circuit）的 BOOT-to-SW 自举电容（bootstrap capacitor）。 |
| `CSS1` | `0.1 uF` | 软启动电容；典型软启动时间约 13.5 ms。 |
| `REN1` | `100 kOhm` | VIN-to-EN 上拉（pull-up），用于自动启动。 |

### 3.2 纹波与峰值电流计算

```
占空比估算 = VOUT / VIN = 3.3 / 12 = 0.275

电感纹波电流：
Delta_IL = (VIN - VOUT) * Duty / (L * fSW)
         = (12 - 3.3) * 0.275 / (10 uH * 340 kHz)
         = 峰峰值约 0.70 A

电感峰值电流：
I_peak = IOUT + Delta_IL / 2
       = 3.0 + 0.70 / 2
       = 约 3.35 A
```

**实际影响：**选择饱和电流明显高于 3.35 A 的电感。首版原型优先选择饱和电流 ≥4.5 A 的器件以留出余量。由于本板散热余量很小，优先选择较低 DCR。根据数据手册（datasheet）确认 RT8296A 的限流值（current limit）。

### 3.3 热分析

```
POUT = 3.3 V × 3 A = 9.9 W

如果效率 = 90%：损耗 ≈ 9.9 × (1/0.90 − 1) = 1.1 W
如果效率 = 85%：损耗 ≈ 9.9 × (1/0.85 − 1) = 1.75 W
```

SOP-8 裸露焊盘（exposed pad）的热性能高度取决于布局铜。必须根据目标 PCB 层叠（stackup）检查 RT8296A 数据手册（datasheet）中的热阻。设计方向紧凑但对热敏感。首版原型应包括：

- `U1` 下方的裸露焊盘（exposed pad）GND 焊接区域。
- 从裸露焊盘连接到 GND 平面（plane）的多个散热过孔（thermal vias）。
- 短而宽的 IN/GND 和 SW/L1/COUT 回路。
- 足够的 +3.3 V 铜面积，避免出现发热的狭窄走线。
- 搭配目标 M.2 模块的满载热测试。

### 3.4 尚未关闭的事项

- 必须根据 Richtek 封装图（package drawing）和 JLC 贴装预览（placement preview）验证 RT8296AHZSP 的精确封装（footprint）。
- `75 kOhm / 24 kOhm` 分压器和 `13 kOhm / 3.3 nF` 补偿网络遵循 Richtek 3.3 V 应用电路（application circuit）。
- EN 和软启动（soft-start）数值遵循 Richtek 参考电路（reference circuit），但仍需进行原型启动和瞬态测试。
- 电感封装、DCR、饱和电流和高度为 `待资料确认`。
- 电容封装、额定电压、介质和直流偏压降额（DC-bias derating）为 `待资料确认`。
- 必须在首版原型上测量热性能。
- MLCC 在直流偏压（DC bias）下的有效电容量可能显著降低。应在首版原型上测试输出瞬态行为。

## 4. PCIe 板边与 M.2 插座

### 4.1 J1 — PCIe 板边金手指

- **PCB 封装（footprint）：**基于 KiCad `Connector_PCBEdge:BUS_PCIexpress_x4` 有效焊盘（active pads）的本地修改 PCIe 板边封装（edge footprint），带有 x8 长度的机械板边（mechanical edge）和无铜虚拟跨度（dummy span）。
- **焊盘约定（pad convention）：**A 焊盘位于 `B.Cu`，B 焊盘位于 `F.Cu`（KiCad 标准）。A/B 方向按 KiCad 约定通过。
- **板框（board outline）：**遵循 `SPEC-PCIE-to-M.2.dxf` 的机械意图，并允许对 J1 区域进行水平微调。
- **x8 虚拟跨度（dummy span）：**设计仅保留 x4 电气铜箔，同时保留 x8 机械长度。剩余的 x4 长度跨度为机械虚拟部分且无铜。有效 x4 与虚拟跨度之间的中部释放缺口（relief cutout）保留，以兼容 x4 插槽的物理结构。x8 虚拟跨度不得增加裸露铜箔。
- **JLCPCB 制造：**有条件 — 板尺寸约为 110 mm × 38 mm，而 JLCPCB 的金手指规则说明，小于 5 cm × 5 cm 的板不提供倒角。

### 4.2 J2 — M.2 M-Key 插座

- **制造商：**UMAX
- **料号：**`91302-42-067RDM`
- **JLCPCB 料号：**`C601195`
- **描述：**M.2 NGFF、M-key、67P、0.5 mm 间距、直角 SMT、4.2 mm 高度、母座。
- **采购：**JLCPCB 原生器件（JLCPCB-native）— EasyEDA 库、SMT 贴装、Economic/Standard PCBA。已下载本地 EasyEDA 数据和 UMAX/JLC 图纸（`datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf`）。
- **BOM 状态：**`待人工确认`。已放置为 PCB J2；完成焊盘方向（pad orientation）和丝印清理（silkscreen cleanup）后 DRC 检查干净。已下载的图纸确认 4.2 mm / 67 个触点 / M-key 标识。缺失的焊盘图形（pad pattern）与当前 M-key 封装一致。
- **BOM 锁定前：**验证 1 脚/正面插入方向、JLC BOM/CPL 接受情况、屏蔽脚、定位柱和 2280 卡插入几何。
- **仅供参考：**TE `1-2199230-5` / `C590854` 仅作为几何参考保留；生产采购偏向 JLC 原生器件（JLC-native）`C601195`。

## 5. 无源器件

### 5.1 电源电感 — L1

- **当前方向：**CENKER `CKST0603-10uH/M`，JLCPCB `C3002639`。
- **规格：**10 uH，额定 4 A / 饱和 5 A，68 mΩ DCR，模压（molded），7.4 × 6.6 mm。
- **原因：**相较更大的 10 mm 级电感更适合当前布局，同时高于计算得到的 3.34 A 峰值。JLCPCB 原生器件（JLCPCB-native）：有器件页面、EasyEDA 库、SMT 贴装、Economic/Standard PCBA。
- **BOM 状态：**`待资料确认`。必须根据供应商图纸或嘉立创/EasyEDA 设计图确认焊盘、封装高度、饱和电流、DCR 和热性能。
- **嘉立创国内页面：**https://www.jlc-smt.com/lcsc/detail/C3002639.html

### 5.2 输入电容 — CIN1、CIN2

- **当前方向：**CCTC `TCC1206X7R106K500HT`，LCSC `C5449000`。
- **规格：**1206，10 uF，50 V，X7R。
- **原因：**较高的额定电压适合 12 V 输入电源轨并能提供直流偏压余量（DC-bias margin）。LCSC 页面显示有 EasyEDA 模型，且有库存。
- **BOM 状态：**`待资料确认`。必须确认 1206 焊盘、直流偏压（DC bias）后有效容量、输入纹波能力和装配条件。
- **LCSC 页面：**https://www.lcsc.com/product-detail/C5449000.html

### 5.3 输出电容 — COUT1、COUT2

- **当前原型器件：**TDK `C2012X5R1C226KT000E`，LCSC/JLCPCB `C76637`。
- **规格：**0805，22 uF，16 V，X5R。
- **原因：**LCSC 页面显示有 EasyEDA 模型，且有库存。
- **锁定前：**验证直流偏压降额（DC-bias derating）。确认 0805 是否足以提供瞬态余量，或者是否需要 1206/1210。如果瞬态/稳定性测试有要求，增加电容量。
- **JLCPCB 料号：**`C76637`；2026-08-18 的实时 Standard-PCBA 预览已接受。

### 5.4 自举（Bootstrap）与软启动电容 — CBOOT1、CSS1

- **CBOOT1：**CCTC `TCC0603X7R104K500CT`，JLCPCB/LCSC `C282519`，100 nF，50 V，X7R，0603。该选择遵循 RT8296A 应用电路（application circuit）。
- **CSS1：**CCTC `TCC0603X7R104K500CT`，JLCPCB/LCSC `C282519`，100 nF，50 V，X7R，0603。
- **BOM 状态：**`待资料确认`。设计值已确认；嘉立创装配库存、封装和扩展库条件待最终 BOM 上传确认。

### 5.5 补偿电容 — CCOMP1

- **当前方向：**Samsung `CL10B332KB8NNNC`，JLCPCB `C1613`。
- **规格：**0603，3.3 nF，50 V，X7R。
- **BOM 状态：**`待原型实测`。JLCPCB 原生器件（JLCPCB-native）。除非补偿复核改变封装，否则使用与评审封装（review footprint）相同的封装系列；嘉立创最终预览和原型稳定性仍待验证。

### 5.6 电阻 — RFB1、RFB2、RCOMP1、REN1、RACT1

- 所有电阻均为 0603、1%（或更高精度）。反馈精度会影响输出电压。
- 精确的 JLC/LCSC 料号已在汇总表和原理图中指定；库存、封装和装配条件待 BOM 上传确认。
- `RCOMP1` 必须在物理位置上靠近 `COMP`。
- 所选绿色 LED 使用 `RACT1` 的 2.2 kΩ 阻值；在原型上确认亮度。

### 5.7 活动指示灯（Activity LED）— DACT1

- 绿色 NationStar `NCD0603G1`、`C84267`、0603，通过 `RACT1` 连接到 +3.3 V。
- 在装配预览和原型上确认极性、CPL 旋转角度（rotation）和亮度。
- 精简评审布局（review layout）中省略 +3.3 V 电源指示灯（power LED），除非后续证明其有用。

### 5.8 M.2 本地去耦 — C_M2_1..4

- M.2 插座附近的紧凑区域内放置四个小型去耦占位器件（placeholder）。
- 不要过度填充连接器逃线区域（connector escape area）。
- 最终数值取决于电源轨布局和模块电流（module current）。
- 精确器件已在原理图和汇总表中指定；库存、装配类别、极性和封装待嘉立创网页预览确认。

## 6. 采购策略

### 6.1 分级

| 等级 | 含义 | 本项目中的用途 |
| --- | --- | --- |
| 等级 1 | 存在 JLCPCB 器件页面、EasyEDA 符号/封装，支持 SMT 贴装，且列出 PCBA 类型 | 首选首版生产路径，但仍需确认当前库存和订单条件。 |
| 等级 2 | 存在 LCSC 器件页面、EasyEDA 模型，有库存或 RFQ 路径 | 可接受，尤其适用于连接器和无源器件，但 BOM 上传时重新核对库存。 |
| 等级 3 | JLC 全球采购、寄售、Taobao、DigiKey 或手工装配 | 仅作为例外路径；必须说明理由并记录明确的风险说明。 |

### 6.2 审计摘要

| 功能 | 当前方向 | JLC/LCSC 状态 | 决策 |
| --- | --- | --- | --- |
| M.2 插座 `J2` | UMAX `91302-42-067RDM`、`C601195` | JLCPCB 页面：等级 1（EasyEDA 库、SMT 贴装、Economic/Standard PCBA）。已下载本地 EasyEDA 数据和图纸。 | 设计已完成；嘉立创已接受；`待人工确认` 1 脚/插入方向和首件配合。 |
| 降压器件 `U1` | Richtek `RT8296AHZSP`、`C259730` | 记录的 JLC Standard-PCBA 预览显示有库存。 | 设计已完成；嘉立创已接受；`待原型实测` 电源稳定性和热性能。 |
| 降压电感 `L1` | CENKER `CKST0603-10uH/M`、`C3002639` | 嘉立创国内页已核验，详情页链接原厂图纸。 | 封装、4 A/5 A、68 mOhm 和推荐焊盘已确认；`待原型实测`温升与饱和裕量。 |
| 输入电容 `CIN1/CIN2` | CCTC `TCC1206X7R106K500HT`、`C5449000` | LCSC 页面：等级 2（EasyEDA 模型，有库存）。 | `待资料确认`；确认直流偏压（DC bias）、纹波和装配条件。 |
| 输出电容 `COUT1/COUT2` | TDK `C2012X5R1C226KT000E`、`C76637` | 记录的 JLC Standard-PCBA 预览已接受。 | 嘉立创已接受；`待资料确认` 直流偏压，并`待原型实测`瞬态行为。 |
| 小型电容 `CBOOT1`、`CSS1`、`CCOMP1` | `C282519`、`C282519`、`C1613` | 实时 JLC Standard-PCBA 预览已接受。 | 采用 Richtek 参考电路（reference）的选择。 |
| 小型电阻和发光二极管（LED） | `C23242`、`C23352`、`C22797`、`C4190`、`C25803`、`C23162`、`C84267` | 观察到修订后器件有 JLC 库存。 | 在重新生成的预览中核对 LED 极性及每一个贴装位置。 |

### 6.3 规则

- 优先选择具有可用 JLCPCB/LCSC 页面、EasyEDA 库、数据手册（datasheet）和 SMT 贴装支持的 JLCPCB / LCSC 器件。
- 只有在关键器件无法以可接受风险通过 JLCPCB/LCSC 采购或装配时，才使用 Taobao、独立分销商、寄售、DigiKey 或手工装配。
- 精确的电阻/LED 小器件 C-number 已在原理图和本地 BOM 中指定；只有当 JLCPCB 上传报告库存、封装、极性或装配类别存在问题时才重新选型。
- 实时预览发现 AX3484ESA / C211632 缺货后，选择了 RT8296AHZSP / C259730；每次下单都要重新检查库存。

## 7. 布局影响

### 7.1 降压（Buck）电源回路优先级

1. 将 `CIN1/CIN2` 紧贴放置在 `IN` 与 `GND` 之间。
2. 确保 `U1` 裸露焊盘（exposed pad）与 GND 牢固连接。
3. 保持 `SW` 铜区紧凑：仅保留 `U1 SW -> L1`。
4. 将 `CBOOT1` 直接放在 `BS` 与 `SW` 之间。
5. 将 `COUT1/COUT2` 放在 `L1` 之后，靠近输出回流路径。
6. 从安静的 +3.3 V 输出节点进行反馈走线，不要从噪声较大的 SW 铜区取样。
7. 使 `FB`、`COMP` 和 `SS` 远离 `SW`。
8. 使反馈和补偿器件靠近 `U1`。
9. 使整个降压电源区域（buck island）远离 REFCLK 和 PCIe 差分对（differential pairs）。
10. 在 `U1` 下方增加裸露焊盘（exposed pad）散热过孔（thermal vias）。

### 7.2 当前 PCB 状态

当前 PCB 已包含对布局最敏感的降压（buck）器件的当前尺寸方向。供应商焊盘图形（land pattern）和生产确认仍是独立检查：

1. `L1` 采用适用于 `C3002639` 的 7.4 mm × 6.6 mm 级封装（footprint）方向。
2. `CIN1/CIN2` 针对 `C5449000` 采用 1206 尺寸输入电容封装。
3. `COUT1/COUT2` 针对 `C76637` 采用 0805 尺寸输出电容封装。
4. 放置这些封装后，降压电源区域（buck island）仍保持 DRC 检查干净。

### 7.3 下一轮 PCB 工作

1. `C3002639` 焊盘已按国内详情页所链接图纸修正；继续核对 `C5449000` 和 `C76637` 的器件外形、直流偏压与在线贴装预览。
2. 确认 `COUT1/COUT2` 是否保持 0805，或改为 1206/1210 以获得更好的直流偏压余量（DC-bias margin）。
3. 验证 `C601195` 和 RT8296AHZSP 封装（footprint）在 JLCPCB BOM/CPL 预览中的接受情况。
4. 使反馈和补偿器件靠近 `U1` 并远离 `SW`。
5. 保持 `SW -> L1` 短且紧凑。
6. 为 `U1` 增加裸露焊盘（exposed pad）散热过孔（thermal vias）。
7. 在可行时使用 0603 或更大的无源器件，以便手工返修。
8. 在 M.2 插座附近使用本地去耦，但不要用电容过度填充连接器逃线区域（connector escape area）。
9. 在所需设计图和装配检查完成前，已放置的封装（footprint）不能视为经供应商验证的生产封装。

### 7.4 风险说明

- RT8296AHZSP / C259730 是选定的降压 IC（buck IC），且为 JLCPCB 原生器件（JLCPCB-native）。库存和装配类别必须在 BOM/CPL 上传期间重新核对。
- 紧凑型 `C3002639` 电感已按国内图纸锁定外形和焊盘；首板仍必须验证热电流裕量。
- MLCC 在直流偏压（DC bias）下的有效电容量可能显著降低。应在首版原型上测试输出瞬态行为。
- 由于 JLCPCB 对小于 5 cm × 5 cm 板的金手指倒角限制，J1 板边金手指制造仍是有条件的。
- 只有在未来有记录的机械问题需要重新考虑时，最终 M.2 放置位置是否保持正面（front-side）或移到背面（back-side）以改善布线才属于 `待人工确认`；当前正式 PCB 是事实基准。
