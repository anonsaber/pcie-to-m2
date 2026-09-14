# 取证报告：M.2 Socket 3 (Mechanical Key M) Pin 69 PEDET 的方向与端接责任

- 任务：01a09ee2（整改④决策取证）
- 提交人：DXF 互通专家
- 日期：2026-09-14
- 目标：判定本板 `RPEDET1`（4.7k 上拉到 +3V3）应**必须贴装**还是**可 DNP**
- 结论方式：决定性原文证据，不许推测

---

## 0. 裁决（先行）

```
RPEDET1 = 必须贴装
```

**依据**：PCI Express M.2 规范把 PEDET 的上拉端接明确判给**平台侧**（"platform located pull-up
resistor"）；congatec AN43 参考设计进一步明确"载板（carrier board）必须提供上拉电阻"。本板
（PCIe CEM 金手指 → M.2 Key M 插座的无源适配板）在电气上**就是该 M.2 插座的平台/载板侧**，
`RPEDET1` 正是规范要求的那个平台上拉电阻。因此：

- **规范符合性**：`RPEDET1` 必须贴装；标 DNP = 不合规（把平台的 PEDET 输入悬空）。
- **功能层面**：本板为纯 PCIe-only 无源通路，模块（NVMe SSD）在 PCIe 模式下把 PEDET 置 NC，
  板上无任何读取方，上游 CEM 也无该信号——**即使不贴，也不会导致 NVMe 枚举失败或链路起不来**。
  但这是"功能性省略"，而非"合规删除"。若要 DNP，必须作为显式豁免记录，不能当作规范允许。

> 一句话：**DNP 不影响本板功能，但不符合 M.2 平台侧设计要求；按规范 RPEDET1 = 必须贴装。**
>
> **本报告结论：`RPEDET1` 必须贴装，DNP 方案已被否决。**（请勿只读前半段「功能无影响」而误读为可 DNP。）

---

## 1. Q1 —— PEDET 是什么？方向如何？

- **全称/功能**：PEDET = **Host Interface Detect / Indication**，即"主机接口类型指示"，是
  **接口协议模式选择（strap）**——告诉平台插入的是 SATA 模块还是 PCIe 模块。**不是**模块在位检测。
- **方向**：**模块 → 平台**（模块输出，平台读取）。规范 Table 33 方向列标 `O`（output from module）。
- **与 PRSNT# 的区别**：`PRSNT#` 是**独立**的"模块在位检测"信号；PEDET 只表达"接口类型
  （SATA/PCIe）"，二者用途不同，不可混为一谈。规范原文亦指出 Socket 2 的 `CONFIG_1`
  与 Socket 3 的 PEDET **功能等价**。

**规范原文（Table 33. Socket 3 System Interface Signal Table）**：

```
PEDET | O | Host I/F Indication; To be grounded for SATA, No Connect for PCIe | 0 V/N C
```

**规范原文（Section 3.3.4.2 PEDET 标题下）**：

```
The interface detect can be used by the host computer to determine the communication
protocol that the M.2 card uses; SATA signaling (low) or PCIe signaling (high) in
conjunction with a platform located pull-up resistor.
```

**规范原文（Socket 2 说明，等价信号）**：

```
The CONFIG_1 pin in these pinouts is equivalent to the PEDET signal used in Socket 3.
```

---

## 2. Q2 —— 端接责任：平台侧还是模块侧？（规范原文）

**判定：上拉（端接）责任在【平台/载板侧】；模块侧只负责"接地(SATA) / 悬空 NC(PCIe)"。**

规范逐条原文：

| 出处 | 原文 | 含义 |
|---|---|---|
| Table 33 | `PEDET | O | Host I/F Indication; To be grounded for SATA, No Connect for PCIe` | 模块侧：SATA 接地、PCIe 悬空 |
| §3.3.4.2 | `... in conjunction with a platform located pull-up resistor.` | **上拉在平台侧** |
| Table 34（SATA 模块）| `PEDET (GND-SATA) 69` | 模块把 69 脚接 GND |
| Table 35（PCIe 模块）| `PEDET (NC-PCIe) 69` | 模块把 69 脚悬空（NC） |
| §5.3 | `The state of the PEDET pin (69) will indicate to the platform which I/F of these two is actually connected.` | 平台读取该电平 |
| Table 48（平台侧 pinout）| `PEDET (NC-PCIe/GND-SATA) 69` | 平台侧为输入，需上拉 |
| §3.3 引言 | `All pinout tables in this section are written from the platform/system point of view...` | 平台视角定义 |

> 注意：这与 `CONFIG_0..3` 的上拉要求是**两条独立要求**（CONFIG 是平台读配置位需上拉，PEDET 是
> 平台读接口类型需上拉）。不能因为本板没做 CONFIG 上拉就推断 PEDET 也可省。

---

## 3. Q3 —— 本板立场与裁定

**本板电气角色**：PCIe CEM 金手指（上游，无 PEDET 信号）→ 无源直连 → M.2 Key M 插座（下游，
插 NVMe SSD）。**本板即该 M.2 插座的"平台侧/载板侧"。**

- 规范把上拉判给平台侧 → **本板必须提供该上拉 → `RPEDET1` 必须贴装**。
- 本板现状（已核对 PCB）：
  - `RPEDET1` = **4.7k**（0603），`pad1 → +3V3`，`pad2 → PEDET`（`PCIe_to_M2.kicad_pcb` L506–572）。
  - `J2 pad 69 → PEDET`（M.2 插座 69 脚，L3148–3156）。
  - **PEDET 网络仅连接以上两处，板上无任何读取方/驱动方**；上游 CEM 无该信号。

**congatec AN43（载板参考设计）原文（p14）**：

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

AN43 p13 参考原理图同页给出载板侧 `R571 / R1%10k0S02`（10k）上拉在 PEDET 网络，并标注
`PEDET = L --> SATA`、`PEDET = NC --> PCIe`。

---

## 4. Q4 —— 若 PEDET 悬空（RPEDET1 不贴）会发生什么？

- **模块侧**：PCIe 模式下 NVMe SSD 把 69 脚设为 **NC**（不驱动，Table 35 / AN43）。
- **板级**：本板无读取方；上游 CEM 无 PEDET。故悬空电平**无人读取**。
- **结论**：**对 NVMe 枚举 / PCIe 链路建立无功能影响**（不会因此认不到盘或 link 起不来）。
  第三个独立来源（EE.SE 适配板设计问答）原文即支持此功能结论：
  > "The PEDET should be irrelevant. It is pulled up by host and it selects between SATA
  > and PCIe mode in Key M based on insertion of SATA or PCIe card. Since your board is
  > Key M host you could pull it up, but if you don't do anything with that info, you
  > might as well skip it."
- **但仍存在两项风险**：① 悬空输入电平不确定，违反平台上拉要求；② 若日后该网被主机/控制逻辑
  读取，浮空会导致接口类型误判（例如误判为 SATA 模式），可能引发异常。**不值得为省一颗电阻
  埋这个隐患。**

---

## 5. Q5 —— 是否有条款要求模块侧强行拉电平、否则平台拒绝/降级？

- **没有**。规范对 PCIe 模块的要求**恰恰就是让 PEDET = NC**（Table 35 `PEDET (NC-PCIe)`；
  AN43 "PEDET signal not connected on M.2 expansion card"）。**PEDET = NC 本身就是 PCIe 的合法编码**。
- 平台侧按 Table 46/48 的配置解码逻辑区分 SATA/PCIe；不存在"模块不接就拒绝 PCIe"的条款。
- 责任归属是**单向**的：模块负责编码（GND/NC），平台负责上拉与解码。

---

## 6. 来源清单（每条：URL + 原文摘录 + 来源性质）

### 来源 A（权威·规范原文）—— PCI Express M.2 Specification, Rev 1.0, Nov 1, 2013
- URL（镜像直链 PDF）：https://myriad.splitkb.com/assets/pdf/m2_spec.pdf
- 落盘：`docs/reference/m2_pin69_pedet/extracts/m2_spec.pdf`，sha256 `28f04afb…`
- 性质：**PRIMARY（PCI-SIG 正式规范）**
- 原文摘录：
  - Table 33：`PEDET | O | Host I/F Indication; To be grounded for SATA, No Connect for PCIe | 0 V/N C`
  - §3.3.4.2：`...SATA signaling (low) or PCIe signaling (high) in conjunction with a platform located pull-up resistor.`
  - §5.3：`The state of the PEDET pin (69) will indicate to the platform which I/F of these two is actually connected.`
  - Table 34/35：`PEDET (GND-SATA) 69` / `PEDET (NC-PCIe) 69`
  - Table 48（平台侧）：`PEDET (NC-PCIe/GND-SATA) 69`
- 截图：`screenshots/m2spec_p133-133.png`、`m2spec_p136-136.png`、`m2spec_p138-138.png`、
  `m2spec_p139-139.png`、`m2spec_p140-140.png`、`m2spec_p155_platform_socket3-155.png`、
  `m2spec_title-001.png`

### 来源 B（权威·厂商参考设计）—— congatec Application Note AN43
《M.2 Pinout Descriptions and Reference Designs》
- URL：https://www.congatec.com/fileadmin/user_upload/Documents/Application_Notes/AN43_M.2_Pinout_Descriptions_and_Reference_Designs.pdf
- 落盘：`docs/reference/m2_pin69_pedet/extracts/an43_p12.txt / an43_p13.txt / an43_p14.txt`
- 性质：**VENDOR REFERENCE DESIGN（模块厂商官方应用笔记，含载板原理图）**
- 原文摘录（p14）：
  - `PEDET low enables SATA (M.2 expansion card connects PEDET signal to GND)`
  - `PEDET high enables PCIe (PEDET signal not connected on M.2 expansion card)`
  - `As the PEDET signal is not connected on the M.2 expansion card when PCIe is enabled, a pull-up resistor is required on the carrier board.`
  - p13 参考图：载板侧 `R571 / R1%10k0S02`（10k）上拉；`PEDET = L --> SATA`、`PEDET = NC --> PCIe`
- 截图：`screenshots/an43-12.png`、`an43-13.png`、`an43-14.png`

### 来源 C（佐证·次级）—— Electrical Engineering Stack Exchange Q665839
《Designing M.2 socket for SSD》（同类"适配板成为 Key M 主机"的问题）
- URL：https://electronics.stackexchange.com/questions/665839/designing-m-2-socket-for-ssd
- 落盘：`docs/reference/m2_pin69_pedet/extracts/ee_se_665839_answer.txt`，截图 `screenshots/ee_se_665839_answer.png`
- 性质：**SECONDARY（社区问答，非规范；但独立命中同一问题）**
- 原文摘录（回答 Justme）：
  - `The PEDET should be irrelevant. It is pulled up by host ... Since your board is Key M host you could pull it up ...`
  - `...it is an outpuy from SSD to put M2 socket from SATA to PCIE mode...`

> 来源 A/B 为两个可独立核查的权威来源（规范 + 厂商参考设计），满足"≥2 独立来源"要求；
> 来源 C 提供功能层面的独立佐证。

---

## 7. 对整改④的建议

1. **保持 `RPEDET1` 贴装**（4.7k → +3V3）。这是规范要求的"平台上拉电阻"，属正确设计，不改。
   - 阻值：规范未强制；AN43 参考设计用 10k，本板 4.7k 偏强但完全在合理范围，无需改动。
2. **不要**将其标为 DNP。若确因"板上无读取方"希望降成本而 DNP，必须：
   - 在文档中记为**"功能性省略、规范非合规"的显式豁免**；且
   - 明确风险：PEDET 输入悬空电平不确定，未来若有读取逻辑将无法区分接口类型。
3. 整改④的其余项不受本结论影响。

---

## 8. 证据落盘位置

```
docs/reference/m2_pin69_pedet/
├── PEDET_forensics_report.md          ← 本报告
├── extracts/
│   ├── m2_spec.pdf                    ← PCI-SIG 规范全文（sha256 28f04afb…）
│   ├── m2spec_psec3342_pedet.txt      ← §3.3.4.2 PEDET 原文
│   ├── m2spec_ptable33_signals.txt    ← Table 33 信号表
│   ├── m2spec_ptable34_sata.txt       ← Table 34 SATA 模块 pinout
│   ├── m2spec_ptable35_pcie.txt       ← Table 35 PCIe 模块 pinout
│   ├── m2spec_ptable48_platform.txt   ← Table 48 平台侧 pinout
│   ├── m2spec_psocket2_config.txt     ← CONFIG_1 ≡ PEDET 说明
│   ├── an43_p12.txt / an43_p13.txt / an43_p14.txt
│   └── ee_se_665839_answer.txt
└── screenshots/
    ├── m2spec_p133-133 / p136-136 / p138-138 / p139-139 / p140-140 / p155_platform_socket3-155 / title-001
    ├── an43-12.png / an43-13.png / an43-14.png
    └── ee_se_665839_answer.png
```
