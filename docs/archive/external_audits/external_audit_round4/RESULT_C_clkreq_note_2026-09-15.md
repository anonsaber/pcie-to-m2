# 整改⑫ 结果：CLKREQ# 原理图注记措辞收紧（只改文字，不改连接）

- 日期：2026-09-15
- 基线提交（改动前）：`9849566876f987f2e564dfe6b126253eb94dab9a`（整改⑪ courtyard 提交）
- 依据：`docs/reference/external_audit_round4/PLAN_C_clkreq_note_2026-09-15.md` **§4.1 推荐版（信息完整）**
- 证据包：`docs/reference/external_audit_round4/extracts/clkreq_note_apply_2026-09-15.txt`
  （sha256 `d664e0b966f3b5997920acf2dad81c1b525ebb9949df525812c8daa38422a039`）
- 约束：**只改文字，不改任何连接、网络名、引脚**；`docs/tracking/OPEN_ITEMS.md` 未改动（由 lead 统一维护）。

---

## 1. 改动位置与内容

**位置**：`PCIe_to_M2.kicad_sch` 第 1352 行的 `(text ...)` 块，`uuid ff5cd6ba-1933-43a3-a3f9-ccbc85366d17` 的 `Control:` 段。

**改前**
```
Control: PERST# J1.A11->J2.50, PEWAKE# J1.B11<->J2.54
  J2.52 CLKREQ# strapped low (clock always requested); J2.69 PEDET pulled up; J2.10 DAS_DSS# drives DACT1
```

**改后**（PLAN_C §4.1 推荐版）
```
Control: PERST# J1.A11->J2.50, PEWAKE# J1.B11<->J2.54
  CLKREQ#: J2.52 tied to GND (J2.51 is GND as well), so the M.2 module always sees
    CLKREQ# low and the reference clock stays enabled (not gated by the module).
    The PCIe CEM x4 edge (J1) offers no CLKREQ# land in our pin table
    (J1.A19 / J1.B12 are reserved and left unconnected), so host-driven CLKREQ#
    hand-off is not available on this adapter; the tie-down is a deliberate choice.
  J2.69 PEDET pulled up; J2.10 DAS_DSS# drives DACT1
```

`Presence:` 段及整块 `(text ...)` 的其余部分逐字未动；`(uuid ...)` 未变。改动仅为一行文本的替换（`clock always requested` 措辞不再残留，新增 `deliberate choice` 的显式说明）。

---

## 2. 验收结论（C-V1–C-V7）

| 项 | 要求 | 实测 | 结论 |
|---|---|---|---|
| **C-V1** | 网表零变化；特别核 `J2.52`/`J2.51`/`J2.53`/`J2.55`/`J2.54` | 改前/改后 `kicad-cli sch export netlist`（同路径导出、剔除 `(date)` 行）**逐行一致**；逐脚：`J2.52=/GND`、`J2.51=/GND`、`J2.54=/PEWAKE#`、`J2.53=/REFCLK_N`、`J2.55=/REFCLK_P`，全部 OK | 通过 |
| **C-V2** | `sch erc --severity-all` = 0 | ERC messages: 0 Errors 0 Warnings 0（ignored checks 列表与改动前一致，未新增） | 通过 |
| **C-V3** | 原生 schematic-parity 4 类仍为 0 | `net_conflict`、`footprint_symbol_field_mismatch`、`extra_footprint`、`footprint_symbol_mismatch` 均 **0**；报告仅剩整改⑪ 的 4 条 courtyard 类 warning（与本改动无关） | 通过 |
| **C-V4** | 铜层 Gerber 逐字节零差异 | 本提交仅改 `.kicad_sch`，PCB 文件逐字节未变；对改前/改后各出一份 Gerber + 钻孔归一化比对：文件集合一致、**归一化后仍不同文件 = 无**、几何/孔径/钻孔指令行差异 = 无 | 通过 |
| **C-V5** | 引脚表 `J1.A19`/`J1.B12` 仍为 `RSVD`，与注记一致 | `tools/audit_external_pinmap.py:64` `"A19": "RSVD"`、`:70` `"B12": "RSVD"`；脚本 PASS | 通过 |
| **C-V6** | 文本自检 | `clock always requested` 计数 = **0**；`CLKREQ#` 计数 = **4**（原 1，新文本 4）；`deliberate choice` 计数 = **1**；禁用措辞扫描命中 0 | 通过 |
| **C-V7** | 14/14 门禁 `exit=0` | 14 道全部 `exit=0` | 通过 |

补充：

- ERC 的 ignored checks 列表（7 项）与改前一致；本改动**未新增**任何 ignored check、未放宽任何断言。
- C-V4 以 `tools/compare_gerber_exports.py` 的**归一化**结果为权威判定（原样比对会含每次导出的时间戳行，共 102 行，不构成实质差异）。

---

## 3. 复现

完整命令见证据包 §I。要点：

```bash
cd /home/okabe/Repo/pcie-to-m2
grep -c 'clock always requested' PCIe_to_M2.kicad_sch          # 期望 0
grep -o 'CLKREQ#' PCIe_to_M2.kicad_sch | wc -l                 # 期望 4
kicad-cli sch erc --severity-all -o /tmp/erc.rpt PCIe_to_M2.kicad_sch
kicad-cli pcb drc --schematic-parity --severity-all --format report -o /tmp/parity.rpt PCIe_to_M2.kicad_pcb
```

---

## 4. 回滚

`git revert <本次提交>`（或 `git checkout 9849566 -- PCIe_to_M2.kicad_sch`）即可恢复原注记；本改动与铜层/网表解耦（C-V1/C-V4 已证）。

---

## 5. 边界

- 只改 `PCIe_to_M2.kicad_sch` 一处文本；未动原理图连接、网络名、引脚、PCB、库、`.kicad_pro`。
- **未改 `docs/tracking/OPEN_ITEMS.md`**：第四轮小节、⑪/⑫ 台账条目、以及「空闲后再访问」「睡眠恢复」两个测试项由 lead 统一登记。
