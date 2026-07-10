# PCIe to M.2 Project Context

## 2026-07-06 — 器件替换 + 封装锁定 + 原理图升级

### 器件替换
- U1 从 RT8296AHZSP 全面替换为 **AX3484ESA (JLCPCB C211632)**
- 所有文件（trace_pcb、trace_sch、kicad_pcb）中的 RT8296 引用已清零
- 引脚完全兼容：BS=BOOT, IN=VIN, SW, GND, FB, COMP, EN, SS, EP=GND

### 封装锁定（A 阶段完成）
所有 `_candidate` / `_review` 占位封装已替换为正式库封装：
- U1: `Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.95x4.9mm_Mask2.71x3.4mm`
- L1: `Inductor_SMD:L_Bourns_SRR1260`
- CIN1/2: `Capacitor_SMD:C_1206_3216Metric`
- COUT1/2: `Capacitor_SMD:C_0805_2012Metric`
- RFB1/2, REN, RCOMP, R_ACT, R_PEDET: `Resistor_SMD:R_0603_1608Metric`
- CBOOT, CSS, CCOMP, C_M2_1~4: `Capacitor_SMD:C_0603_1608Metric`
- D_ACT: `LED_SMD:LED_0603_1608Metric`
- J1: `Production:PCIe_x8_mech_x4_active_edge`（板边金手指，无法用通用库替换，已锁定）
- J2: `Production:UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195`（保持不变）

### J1 设计确认
- J1 是 **PCB 板边金手指**，不是插座
- pad 分配：A1~A32 + B1~B32 = 64 pin，完整 PCIe x4 CEM 规格
- x8 dummy 段：Edge.Cuts 机械轮廓延伸，无铜 pad，用于兼容 x8 物理插槽
- 金手指工艺要求：ENIG + 30° 倒角，仅限 active x4 区域

### 原理图升级（B 阶段完成）
- trace_sch 从 block diagram 升级为完整技术规格文档（Rev B）
- 包含：完整引脚映射表、元器件清单（含封装+型号）、信号路由说明、叠层建议、受控阻抗目标
- 所有 PCIe 差分对路由路径已明确记录（J1 -> J2 直通）
- Vout 计算验证：0.8 × (1 + 75k/24k) = 3.30V ✓

### 下一步
- **C 阶段**：布线（电源区先行，差分对受控阻抗）
- 4层板叠层：L1=F.Cu 信号, L2=GND 参考, L3=+3V3 分配, L4=B.Cu 信号+GND填充
- REFCLK_P/N：J1.A13(B14) → J2.55，85Ω 差分
- 所有 PCIe 差分对：85Ω 差分，等长匹配
