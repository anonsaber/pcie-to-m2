# 声明 01：设备性质与电气/机械形态

状态：初稿（2026-09-14）。本声明的每一项事实均可在仓库内文件中直接核实，证据指针见文末。

## 声明内容

1. **设备本质**：这是一块 **PCIe x4 → M.2 转接卡**——插入标准主板的 PCIe 插槽，把插槽提供的 PCIe x4 链路转换为一个 M.2 **M-Key** 插座，用于安装 **NVMe SSD**（PCIe 协议的 M.2 盘）。

2. **供电方式**：SSD 所需的 3.3V 由插槽 12V 经板上的 RT8296A 同步降压电路提供，标称设计电流 3A。板上没有 PCIe 出入（switch）或协议转换芯片。

3. **电气形态：仅 x4 有效触点**。J1 金手指封装共 64 个焊盘（A1–A32 / B1–B32 两侧各 32），与 KiCad 官方封装库 `Connector_PCBEdge:BUS_PCIexpress_x4` 逐脚几何一致；不存在 x8 及以上的电气触点。

4. **机械形态：x8 长度的插边外形**。插边按 x8 长度制作，但**超出标准 x4 触点的后半部分没有金手指（无焊盘），也没有铺铜**——该区域由工程内两个铺铜禁区强制保证：`J1_DUMMY_ALL_COPPER_KEEPOUT` 与 `J1_BEVEL_INNER_COPPER_KEEPOUT`（声明为 `copperpour not_allowed`，覆盖插边后段直至板边倒角区）。

## 本声明不声称

- 不声称本卡已通过 PCIe Gen3 信号完整性验证（目前无仿真或眼图测试数据）。
- 不支持 SATA 协议的 M.2 SSD（板上无协议转换芯片，SATA 盘插入后无法工作）。
- 不声称支持完整的时钟门控/低功耗握手（J2.52 CLKREQ# 固定接地，参考时钟常开）。

## 证据指针（仓库内）

| 事实 | 证据 |
|---|---|
| J1 为 x4 电气触点（64 焊盘） | `PCIe_to_M2.kicad_pcb` 中 J1 封装焊盘清单；与 KiCad 官方 `Connector_PCBEdge:BUS_PCIexpress_x4` 逐脚比对记录见核验文档 |
| x8 长度插边、后段无金手指无铺铜 | `PCIe_to_M2.kicad_pcb` 中 `J1_DUMMY_ALL_COPPER_KEEPOUT`、`J1_BEVEL_INNER_COPPER_KEEPOUT` 两个 keepout 定义 |
| M-Key 插座 | `libraries/Production.pretty/UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195.kicad_mod`（UMAX C601195，M-Key） |
| 12V→3.3V 降压、3A | `docs/design/DESIGN.md`、`docs/production/BOM.md`（U1 = RT8296AHZSP） |
| 无协议转换芯片、仅 NVMe | `docs/design/DESIGN.md`；BOM 中无 switch/bridge 器件 |
