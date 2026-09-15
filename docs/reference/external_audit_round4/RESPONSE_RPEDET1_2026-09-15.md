# 致审核方：关于第四轮审核意见③（`RPEDET1` 是否可精简）的书面答复

- 日期：2026-09-15
- 事由：第四轮外部审核提出「`RPEDET1` 以後精简物料可考虑不装，不是 PCIe 基本功能必需」
- 答复结论：**维持「`RPEDET1` 必须贴装」；本次不采纳 DNP 建议。**
- 答复对象：外部审核人员（本文件可直接转交）

---

## 1. 结论与一句话理由

`RPEDET1`（4.7k，`+3V3 → M.2 pin 69 PEDET`）**必须贴装**。

理由一句话：**PEDET 的上拉端接责任在规范的原文里被判给「平台侧」，而本板在电气上就是该 M.2 插座的平台侧/载板侧；省掉它等于让平台侧的 PEDET 输入悬空，属不符合 M.2 平台侧设计要求，而不是「功能上不需要」。**

审核意见中「不是 PCIe 基本功能必需」这一判断，在**功能/枚举层面我们同意**（见第 3 节），但它推导不出「可以不装」——因为该器件的合规依据不是「PCIe 链路能否起来」，而是「平台侧是否满足 M.2 接口类型检测的端接要求」。这两件事在规范中是两条独立的判据。

---

## 2. 原始依据（可独立核查）

### 依据 A — PCI Express M.2 Specification, Rev 1.0, 2013-11-01（PCI-SIG 正式规范）

| 出处 | 原文 | 指向 |
| --- | --- | --- |
| §3.3.4.2 PEDET | `... SATA signaling (low) or PCIe signaling (high) in conjunction with a **platform located pull-up resistor**.` | 上拉电阻位于**平台侧** |
| Table 33（Socket 3 信号表） | `PEDET | O | Host I/F Indication; To be grounded for SATA, No Connect for PCIe` | 模块侧只负责「接地/悬空」编码 |
| Table 34 / 35 | `PEDET (GND-SATA) 69` / `PEDET (NC-PCIe) 69` | PCIe 模块把 69 脚**置 NC** |
| §5.3 | `The state of the PEDET pin (69) will indicate to the platform which I/F ... is actually connected.` | **平台读取**该电平 |
| Table 48（平台侧 pinout） | `PEDET (NC-PCIe/GND-SATA) 69` | 平台侧为输入，需上拉 |
| §3.3 引言 | `All pinout tables in this section are written from the platform/system point of view.` | 规范以平台视角定义 |

规范全文与逐条摘录已落盘：`docs/reference/m2_pin69_pedet/extracts/m2_spec.pdf`（sha256 `28f04afb…`），页级截图见同目录 `screenshots/`。

### 依据 B — congatec Application Note AN43《M.2 Pinout Descriptions and Reference Designs》（模块厂商官方参考设计）

p14 原文：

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

p13 参考原理图同页给出**载板侧** `R571`（10k）上拉在 PEDET 网络，并标注 `PEDET = L → SATA`、`PEDET = NC → PCIe`。

落盘：`docs/reference/m2_pin69_pedet/extracts/an43_p12.txt / p13.txt / p14.txt` + 截图。

> 依据 A、B 为两个可独立核查的来源（规范 + 厂商参考设计），且 B 的结论（"a pull-up resistor is required on the carrier board"）与 A 的 §3.3.4.2 完全一致。

---

## 3. 对审核意见的正面回应：为什么「功能上不是必需」成立，但仍必须贴装

审核意见在**功能层面是对的**，我们不回避：

- 本板是纯 PCIe 通路（CEM 金手指 → 无源直连 → M.2 Key M 插座）。
- 模块在 PCIe 模式下把 PEDET 置 **NC**（规范 Table 35 / AN43），即**不驱动**该网。
- 本板上 PEDET 网络**没有任何读取方**；上游 CEM 侧也不存在 PEDET 信号。
- 因此该网即使悬空，**无人在读**，不会导致 NVMe 无法枚举或链路起不来。

**但这恰恰是「功能性省略」，不是「规范允许删除」。** 判定合规性的依据是第 2 节的端接责任归属，而不是第 3 节的功能后果。若因「功能上无影响」而 DNP，本质上是把一个**平台侧必需的上拉**删除，形成：

1. **不符合 M.2 平台侧设计要求**——平台侧 PEDET 输入悬空，输入电平不确定；
2. **隐性风险**——日后该网络一旦被任何主机侧逻辑读取（例如复用为接口类型判定的控制位），浮空会误判接口类型（如误判为 SATA 模式）。为省一颗 0603 电阻留下这一隐患，收益与风险不成比例。

补充说明：这与 `CONFIG_0..3` 的上拉是**两条独立要求**，不能因本板未做 CONFIG 上拉就推断 PEDET 亦可省。

---

## 4. 若将来确要 DNP 的处置口径（本次不适用）

本项目不接受把 `RPEDET1` 当作默认精简项。若未来出于任何原因确需 DNP，必须：

1. 以**显式合规偏离**（explicit compliance deviation）单独登记，写明「功能上无影响、不符合 M.2 平台侧端接要求」；
2. 由项目负责人批准，并在变更记录中保留第 2 节依据 A/B 的对照；
3. 在偏离说明中明示第 3 节第 2 条的风险。

在此之前，BOM 与贴装文件中的 `RPEDET1` **保持贴装**。

---

## 5. 关于审核意见的依据

本次审核意见未附新的原始依据（primary source）。若审核方掌握与本答复第 2 节相冲突的规范条款、勘误或厂商文件，请提供出处；我们会在核对原文后重新评估本裁决。

---

## 6. 证据索引

| 内容 | 位置 |
| --- | --- |
| 完整取证报告（结论与逐条原文） | `docs/reference/m2_pin69_pedet/PEDET_forensics_report.md` |
| 规范 PDF（sha256 已记录） | `docs/reference/m2_pin69_pedet/extracts/m2_spec.pdf` |
| 规范逐条摘录 | `docs/reference/m2_pin69_pedet/extracts/m2spec_p*.txt` |
| AN43 逐页摘录 | `docs/reference/m2_pin69_pedet/extracts/an43_p12.txt … an43_p14.txt` |
| 页级截图 | `docs/reference/m2_pin69_pedet/screenshots/` |
| 本板实现（`RPEDET1` 4.7k / pad1→`+3V3`、pad2→PEDET；`J2.69 → PEDET`） | `PCIe_to_M2.kicad_pcb`、`PCIe_to_M2.kicad_sch` |
| 本节裁决登记 | `docs/tracking/OPEN_ITEMS.md`「第四轮外部审核评估」③ |
