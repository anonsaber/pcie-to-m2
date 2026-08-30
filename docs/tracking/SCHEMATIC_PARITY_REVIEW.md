# 原理图与 PCB 一致性审查

本文档记录原理图与 PCB 的网络、位号和封装元数据差异。它不替代 ERC、DRC、BOM/CPL 预览或实物验证。

## 1. 2026-08-24 复核结果

- KiCad 10.0.5 ERC：`0` 错误，`0` 警告。
- KiCad 10.0.5 DRC：`0` 违规，`0` 未连接焊盘，`0` 封装错误。
- `tools/verify_schematic_pcb_parity.py`：所有已连接的原理图引脚均能在 PCB 上找到同位号、同引脚号和同网络，网络差异为 `0`。
- `tools/audit_external_pinmap.py`：不依赖原理图/PCB 彼此一致这一前提，另外按 KiCad 10.0.5 自带 `Bus_PCI_Express_x4`、已审查的 M.2 Socket 3 引脚表核对 J1/J2；同时锁定 J1 A 面在 B.Cu、B 面在 F.Cu、有效焊盘尺寸和 `DESIGN.md` 九组高速映射。
- `tools/audit_documented_bom.py`：正式装配清单的 21 个贴装位号和 14 个唯一 C-number 均在可读 BOM 与嘉立创国内站证据矩阵中找到相同 MPN 和正式封装。
- BOM/CPL 本地检查：`21` 个装配位号的数值、封装和嘉立创料号全部一致；J2 为 `Top / 90 deg / C601195`。
- `tools/audit_j1_dummy_no_copper.py`：J1 恰有 `A1-A32/B1-B32` 共 64 个有效接触焊盘；x8-only dummy 舌片四层禁铜且无阻焊开窗。
- `tools/audit_j2_orientation.py`：J2 为正面/90°，1 脚端和朝向 2260 板载支柱的插卡轴已锁定；2280 目标由打印转接件延伸，实际机械配合仍需首件验证。

## 2. 本次修正

复核发现补偿网络的元件顺序在原理图和 PCB 之间不同：

- 原理图原为 `COMP -> CCOMP1 -> RCOMP1 -> GND`。
- PCB 实际铜箔为 `COMP -> RCOMP1 -> CCOMP1 -> GND`。

两者在电气上都是串联 RC，但原理图必须表达真实焊盘网络。现已将原理图修正为 PCB 的实际顺序。

PCB 中 `RACT1` 的 Value 字段曾被误写为 `13k`；原理图、正式 BOM 和 JLC 料号 `C4190` 均表明它应为 `2.2k`，现已修正 PCB 元数据。该修正不改变铜箔、焊盘或位置。

复核还发现 `C_M2_1/2` 在 PCB 中沿用了早期 `candidate` 0805 封装，而原理图和 BOM 使用 KiCad 标准 0805。现已统一为 `Capacitor_SMD:C_0805_2012Metric`，并把两处焊盘改为相同的 IPC nominal 0805 几何。BOM/CPL 工具随后增加了数值、封装和料号硬校验，防止同类差异再次静默通过。

## 3. 明确允许的 PCB-only 对象

- `H3`：M.2 2260 接地支柱，是机械件，不进入 SMT BOM/CPL。
- `H4` / `H5`：打印转接件使用的 M3 NPTH，是机械孔，不进入 SMT BOM/CPL。
- `J2.76` / `J2.77`：生产封装中的接地外壳焊盘，不属于 67 个 M.2 信号触点。
- 原理图中明确 no-connect 的引脚不参与已连接网络比对。

## 4. 明确保留的结构差异

- J1 的电气符号只表达有效 x4 引脚；PCB 额外表达 x8 机械舌片和 dummy 四层禁铜区。该差异不能用于放宽 A/B 面或网络检查。
- H3/H4/H5 只存在于 PCB，是不进入 SMT BOM/CPL 的机械对象。
- 除上述 J1 机械表达和 PCB-only 对象外，21 个贴装位号的 Value、Footprint 和 C-number 不允许存在未记录差异。

## 5. 重跑方法

```sh
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 \
  tools/verify_schematic_pcb_parity.py PCIe_to_M2.kicad_sch PCIe_to_M2.kicad_pcb
```

任何原理图连接、PCB 网络、封装引脚或位号变更后，都必须重跑本检查、外部引脚映射、文档 BOM 覆盖、ERC、DRC、J1 dummy 审计和 BOM/CPL 验证。没有 KiCad 的文档编辑环境不得把检查状态更新为 PASS。
