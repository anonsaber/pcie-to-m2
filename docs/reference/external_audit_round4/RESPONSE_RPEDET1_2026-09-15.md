# 关于审核意见「`PEDET` 上拉电阻（pin 69）可考虑不装」的书面答复

- 日期：2026-09-15
- 事由：贵方在第四轮审核中提出「该板上为 M.2 pin 69 `PEDET` 配置的上拉电阻并非 PCIe 基本功能所必需，后续精简物料时可考虑不装」
- 答复结论：**维持「该上拉电阻必须贴装」；本次不采纳不装（DNP）的建议。**
- 说明：本答复为自包含文件，文中所有引用均给出可独立获取的公开出处，无需查阅我方内部资料。

---

## 1. 结论与一句话理由

**该上拉电阻必须贴装。**

理由一句话：**`PEDET` 的上拉端接责任在规范原文中被判给「平台侧」，而本卡在电气上就是该 M.2 插座的平台侧/载板侧；省掉它等于让平台侧的 `PEDET` 输入悬空，属不符合 M.2 平台侧设计要求，而不是「功能上不需要」。**

贵方「不是 PCIe 基本功能必需」这一判断，**在功能/枚举层面我方同意**（见第 3 节），但它推导不出「可以不装」——因为该器件的合规依据不是「PCIe 链路能否起来」，而是「平台侧是否满足 M.2 接口类型检测的端接要求」。这两件事在规范中是两条独立的判据。

---

## 2. 原始依据（均可独立核查）

### 依据 A — PCI Express M.2 Specification, Rev 1.0（PCI-SIG 正式规范）

| 出处 | 原文 | 指向 |
| --- | --- | --- |
| §3.3.4.2 PEDET | `... SATA signaling (low) or PCIe signaling (high) in conjunction with a **platform located pull-up resistor**.` | 上拉电阻位于**平台侧** |
| Table 33（Socket 3 信号表） | `PEDET | O | Host I/F Indication; To be grounded for SATA, No Connect for PCIe` | 模块侧只负责「接地/悬空」编码 |
| Table 34 / 35（模块侧 pinout） | `PEDET (GND-SATA) 69` / `PEDET (NC-PCIe) 69` | PCIe 模块把 69 脚**置 NC** |
| §5.3 | `The state of the PEDET pin (69) will indicate to the platform which I/F ... is actually connected.` | **平台读取**该电平 |
| Table 48（平台侧 pinout） | `PEDET (NC-PCIe/GND-SATA) 69` | 平台侧为输入，需上拉 |
| §3.3 引言 | `All pinout tables in this section are written from the platform/system point of view.` | 规范以平台视角定义 |

规范由 PCI-SIG 公开发布，可经 PCI-SIG 官方渠道获取 `PCI Express M.2 Specification` 全文核对上述条款与表号。

### 依据 B — congatec Application Note AN43《M.2 Pinout Descriptions and Reference Designs》

公开下载地址：
`https://www.congatec.com/fileadmin/user_upload/Documents/Application_Notes/AN43_M.2_Pinout_Descriptions_and_Reference_Designs.pdf`

p14「4.3 Design Notes」原文：

```
The PEDET signal enables the appropriate host interface. The M.2 expansion card connects
the PEDET signal accordingly:
 •    PEDET low enables SATA (M.2 expansion card connects PEDET signal to GND)
 •    PEDET high enables PCIe (PEDET signal not connected on M.2 expansion card)
...
Note
 As the PEDET signal is not connected on the M.2 expansion card when PCIe is enabled,
 a pull-up resistor is required on the carrier board.
```

同一文件 p13 的参考原理图中，该上拉（标号 `R571`，`10k`）画在**载板侧**的 `PEDET` 网络上，并标注 `PEDET = L --> SATA`、`PEDET = NC --> PCIe`。

> 依据 A、B 为两个可独立获取的来源（PCI-SIG 规范 + 模块厂商官方参考设计），且 B 的结论（"a pull-up resistor is required on the carrier board"）与 A 的 §3.3.4.2 完全一致。

---

## 3. 对审核意见的正面回应：为什么「功能上不是必需」成立，但仍必须贴装

贵方在**功能层面是对的**，我方不回避：

- 本卡是纯 PCIe 通路：标准 PCIe CEM x4 板边金手指 → 无源直连 → M.2 Key M 插座。
- 模块在 PCIe 模式下把 `PEDET` 置 **NC**（规范 Table 35；AN43 p14），即**不驱动**该网。
- 本卡上 `PEDET` 网络**没有任何读取方**；上游 CEM 侧也不存在 `PEDET` 信号。
- 因此该网即使悬空，**无人在读**，不会导致 NVMe 无法枚举或链路起不来。

**但这恰恰是「功能性省略」，不是「规范允许删除」。** 判定合规性的依据是第 2 节的端接责任归属，而不是第 3 节的功能后果。若因「功能上无影响」而不装，本质上是把一个**平台侧必需的上拉**删除，形成：

1. **不符合 M.2 平台侧设计要求**——平台侧 `PEDET` 输入悬空，输入电平不确定；
2. **隐性风险**——日后该网络一旦被任何主机侧逻辑读取（例如复用为接口类型判定的控制位），浮空会误判接口类型（如误判为 SATA 模式）。为省一颗 0603 电阻留下这一隐患，收益与风险不成比例。

补充说明：这与 `CONFIG_0..3` 的上拉是**两条独立要求**，不能因本卡未做 CONFIG 上拉就推断 `PEDET` 亦可省。

---

## 4. 本卡上的实现（供对照）

- M.2 Key M 插座 pin 69（`PEDET`）经一颗 **4.7 kΩ 0603 电阻（位号 `RPEDET1`）上拉到本卡 `+3V3`**。
- 该网络在本卡上仅连接「该上拉」与「插座 pin 69」两端，无其他器件。
- 若将该电阻不装，则该网络在本卡上成为悬空节点（板外亦无第二来源）。

---

## 5. 若将来确要 DNP 的处置口径（本次不适用）

本项目不接受把该上拉电阻当作默认精简项。若未来出于任何原因确需不装，必须：

1. 以**显式合规偏离**（explicit compliance deviation）单独登记，写明「功能上无影响、不符合 M.2 平台侧端接要求」；
2. 由项目负责人批准，并保留第 2 节依据 A/B 的对照；
3. 在偏离说明中明示第 3 节第 2 条的风险。

在此之前，物料清单与贴装文件中的 `RPEDET1` **保持贴装**。

---

## 6. 关于本次审核意见的依据

贵方本次意见未附新的原始依据（primary source）。若贵方掌握与本答复第 2 节相冲突的规范条款、勘误或厂商文件，请提供出处；我方会在核对原文后重新评估本裁决。
