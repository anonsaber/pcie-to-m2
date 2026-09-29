# 预案 C：`J2.52 CLKREQ#` 原理图注记措辞收紧

> 状态：**预案，未执行**。对应第四轮审核条目 ④。本任务不改设计，本文件只给出**建议替换文本**与依据。
> 目标文件：`PCIe_to_M2.kicad_sch`（第 1352 行的那段 `(text ...)`，`uuid ff5cd6ba-1933-43a3-a3f9-ccbc85366d17`）。

---

## 1. 现状

`PCIe_to_M2.kicad_sch:1352`（Signal Map 注记）中，`Control:` 段的原文是：

```
Control: PERST# J1.A11->J2.50, PEWAKE# J1.B11<->J2.54
  J2.52 CLKREQ# strapped low (clock always requested); J2.69 PEDET pulled up; J2.10 DAS_DSS# drives DACT1
Presence: J1.A1 strapped to furthest J1.B31 for x4 detection
```

审核条目 ④ 关注的就是 `J2.52 CLKREQ#` 被直接接地这件事。

---

## 2. 复核用的事实（本次实测）

| 事实 | 证据 |
| --- | --- |
| `J2.52`（M.2 `CLKREQ#` 触点）网络 = `/GND` | 板内实测（`find_net` / `GetNetname()`） |
| 相邻的 `J2.51` 网络 = `/GND` | 同上 |
| `J2.53` / `J2.55` = `/REFCLK_N` / `/REFCLK_P`；`J2.54` = `/PEWAKE#` | 同上 |
| `J1.A19`、`J1.B12` **未连接**；本仓引脚表中标注为 `RSVD` | 板内实测 + `tools/audit_external_pinmap.py` 的 PCIe CEM x4 引脚表 |
| `J1.B11` = `/PEWAKE#`，`J1.A11` = `/PERST#` | 板内实测 |

**关键点**：`J1` 是 PCIe CEM x4 金手指，按本仓采用的引脚表，其 **A19 / B12 位置是保留位（`RSVD`）**，本板也没有把 `CLKREQ#` 引到金手指上。也就是说，**本适配卡与宿主之间没有 `CLKREQ#` 这条握手线**；`J2` 侧的 `CLKREQ#` 只能由本板自行给电平。

---

## 3. 现有措辞的问题

`(clock always requested)` 是一句**功能性推断**，容易被读成「本板实现了时钟请求功能」。实际情况是：

- 本板只是把 `J2.52` 接到了 `GND`（一个**固定电平**），并没有做任何请求逻辑；
- 模块因此**始终看到 `CLKREQ#` 被拉低** → 参考时钟**不经过模块的门控**；
- 由于金手指侧没有 `CLKREQ#` 可用，这属于**本设计的取舍**，而不是「实现了 CLKREQ# 功能」。

措辞过于乐观会让后续评审以为存在一条实际并不存在的握手通路。

---

## 4. 建议替换文本（草案，未执行）

### 4.1 推荐版（信息完整）

把 `Control:` 段的第二行替换为：

```
  CLKREQ#: J2.52 tied to GND (J2.51 is GND as well), so the M.2 module always sees
    CLKREQ# low and the reference clock stays enabled (not gated by the module).
    The PCIe CEM x4 edge (J1) offers no CLKREQ# land in our pin table
    (J1.A19 / J1.B12 are reserved and left unconnected), so host-driven CLKREQ#
    hand-off is not available on this adapter; the tie-down is a deliberate choice.
  J2.69 PEDET pulled up; J2.10 DAS_DSS# drives DACT1
```

### 4.2 精简版（保持原注记长度）

```
  CLKREQ#: J2.52 tied to GND (J2.51 also GND) - module always sees it low and keeps
    the reference clock enabled; J1 (CEM x4) has no CLKREQ# land (A19/B12 reserved),
    so this tie-down is a deliberate choice, not a handshake.
  J2.69 PEDET pulled up; J2.10 DAS_DSS# drives DACT1
```

两版都刻意做到：

- 只陈述**接线事实**（接到 `GND`）与**直接后果**（模块始终看到低电平、参考时钟不被门控）；
- 明确写出**没有 `CLKREQ#` 金手指通路**及原因是引脚保留，避免读者误以为存在握手；
- 用 `deliberate choice` 标明这是设计取舍，而不是缺陷或遗漏。

---

## 5. 明确不建议的措辞

| 措辞 | 为什么不建议 |
| --- | --- |
| `clock always requested` | 暗示实现了「时钟请求」这一功能，实际只是固定拉低 |
| `CLKREQ# disabled` / `not used` | 与事实不符：`J2.52` 是被接到 `GND` 的，不是悬空 |
| `strapped to enable clock` | 把「不门控」说成「启用」，因果反了 |
| `per spec` / `per M.2 spec` | 本设计是**偏离**宿主驱动语义的取舍，不应写成符合规范 |

---

## 6. 若裁决要做：执行步骤与验收

1. 在 **原理图**上把上述 `(text ...)` 的第二行替换为 §4 的任选版本（只改文字，**不改任何连接**）。
2. 同步核对：本次改动**不得**触碰 `J2.52` 的接线、`J2` 的任何引脚、或网络名。
3. 验收：

| # | 条件 | 判定 |
| --- | --- | --- |
| C-V1 | 网表零变化：所有网络名与连接关系不变 | `kicad-cli sch erc` + 板内网表对比（含 `J2.52 = /GND`） |
| C-V2 | 原理图 ERC = 0 | `kicad-cli sch erc` |
| C-V3 | 原生 schematic-parity 4 类仍为 0 | `kicad-cli pcb drc --schematic-parity --severity-all` |
| C-V4 | 铜层 Gerber / 几何零差异 | `tools/compare_gerber_exports.py`，`other == 0` |
| C-V5 | `J1` 引脚表中 `A19`/`B12` 仍标注 `RSVD`，与注记文字一致 | 复核 `tools/audit_external_pinmap.py` |
| C-V6 | 注记自检：`grep -c "CLKREQ#" PCIe_to_M2.kicad_sch` 与预期一致，且无 `clock always requested` 残留 | 文本自检 |

4. 影响面：**仅原理图文字**；不涉及板、库、制造文件。

---

## 7. 边界

- 本预案**只改注记文字**，不改变电气行为。
- 若裁决认为「保留原文」也可接受，则应**在文末追加一句限定**（说明金手指侧无 `CLKREQ#` 通路），而不是维持原样——因为原措辞的歧义正是审核关注点。
- 本文件所述「金手指无 `CLKREQ#` 通路」依据的是**本仓自己的引脚表**（`tools/audit_external_pinmap.py`）。若将来采用不同的 CEM 引脚定义，本节结论需重核。
