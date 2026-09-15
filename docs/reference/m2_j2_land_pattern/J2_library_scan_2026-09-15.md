# J2 库焊盘角 90° 修复——独立复核 + 本地库同类缺陷扩展扫描

| 项 | 值 |
| --- | --- |
| 任务 | `01a0a3cb-d4ff-77d3-a1c1-809bae6c1e51`（独立复核：J2 库焊盘角 90° 修复 + 本地库同类缺陷扩展扫描） |
| 执行 | Copper（teammate），2026-09-15 |
| 基线 | `origin/main = f0ae0ca`；被复核修复 = `736fe97`（父提交 `736fe97^`） |
| 复核对象 | `libraries/Production.pretty/UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195.kicad_mod`（67 个焊盘相对角 90° → 0°） |
| 方法 | 自建脚本 `extracts/scan_local_library_equivalence_2026-09-15.py`，**未调用** `tools/verify_j2_library_equivalence.py` |
| 原始输出 | `extracts/scan_local_library_after_2026-09-15.txt`（修复版）、`extracts/scan_local_library_prefix_736fe97parent_2026-09-15.txt`（修复前） |

---

## 0. 结论摘要

| # | 结论 | 判据 |
| --- | --- | --- |
| 1 | **修复有效，独立复现成功，关键数值与 lead 一致。** | 库重放 ↔ 板内 J2 副本：**67 个焊盘角度 0 项不匹配**、位置 0 项不匹配、焊盘签名（尺寸/形状/属性/层归属/余量/钻孔/偏移）0 项不匹配、F.Cu 有效多边形最大对称差 **0.000000000 mm²**；pad 5/7 铜重叠 **0.000000 mm²** |
| 2 | **检出能力已证明。** | 把库文件临时换回 `736fe97^` 后，同一脚本报出 **67 项角度不匹配（每项恰好 90.000°）**、pad 5/7 重叠 **0.314970 mm²**（与 lead 值逐位一致） |
| 3 | **与 09-14 端固定焊盘整改不冲突。** | pad 1 / pad 75 的层归属、阻焊余量、F.Cu 多边形（含全部顶点）、封装级 F.Paste 矩形尺寸与位置在库与板两侧完全一致 |
| 4 | **扩展扫描：33 个本地库封装，32 个四姿态零重叠；板内 9 个本地库实例生产层（F.Cu/F.Mask/F.Paste）全部零差异。** | §3.1 / §3.2 |
| 5 | **J2 唯一的库内焊盘重叠（pad 1 ↔ pad 3，0.010000 mm²）经查为同网络 GND 的冗余焊盘构造，修复前后均存在，非安全相关几何差。** | §3.4 |
| 6 | **另发现 2 处库↔板差异（L1、U1），全部落在非生产层（F.Courtyard / F.Fab / F.SilkS），铜/阻焊/钢网零差异。** 归类见 §3.5，需 lead 知悉（含 1 项 DRC 检查能力缺口）。 | §3.5 |

> **未发现 J2 之外需要修改库文件的安全相关几何差。** 本次复核未改动任何库/原理图/PCB/脚本。

---

## 1. 复核方法

任务要求不得以 `tools/verify_j2_library_equivalence.py` 为唯一依据。本复核自建四套方法：

- **方法 A（KiCad API 等价比较）**：`pcbnew.FootprintLoad()` 把库封装放到与板上实例**相同的全局位置与角度**，逐焊盘比较
  ① 绝对角 `GetOrientationDegrees()`；② 全局位置 `GetPosition()`；
  ③ **焊盘签名**（尺寸、形状、属性、**层归属** `GetLayerSet()`、**局部阻焊余量**、**局部钢网余量**、钻孔、偏移）；
  ④ F.Cu 有效多边形 `GetEffectivePolygon()` 的**对称差面积**；
  再逐层（F.Cu / F.Mask / F.Paste / F.SilkS / F.Fab / F.Courtyard / Edge.Cuts / B.* / Cmts.User）比较**封装级图形**的并集多边形对称差。
- **方法 B（独立交叉校验）**：抽出焊盘多边形轮廓点，用纯 Python **网格扫描法**（步长 2 µm，奇偶规则）重算交集面积，绕过 `SHAPE_POLY_SET` 布尔运算；并与解析预期值 `(1.55 − 0.5001) × 0.30 = 0.314970 mm²` 核对。
- **方法 C（放置无关的同类缺陷扫描）**：每个本地库封装在 **0°/90°/180°/270°** 四姿态下重放，对**同一铜层**上的焊盘两两求 F.Cu / B.Cu 重叠面积取最大。角度错位会让相邻焊盘压叠（0.5 mm 间距、1.55 mm 长轴 → 约 0.315 mm²），故判据与板上姿态无关，可用于**没有板内副本**的库封装。
- **方法 D（静态角度分布）**：焊盘相对角直方图；"绝对角污染"签名为单个非零角支配多数焊盘。

### 1.1 两个必须写明的量测陷阱（本复核踩到并已修正）

1. **`pad.TransformShapeToPolygon(sp, layer, …)` 与 `pad.GetEffectivePolygon(layer)` 对焊盘不按层过滤。**
   实测：对同一个焊盘传 `F.Cu` / `F.Mask` / `F.Paste` / `B.Cu` 得到**完全相同**的多边形（例如 pad 3，其层归属只有 `F.Cu`，传 `F.Mask` 仍返回 0.1000 × 0.1000 的矩形）。
   ⇒ "三个层各比一遍且都相等"**不能**作为"逐层一致"的证据，那是同一次比较的重复。正确的逐层口径 = **层归属 + 局部阻焊/钢网余量 + 封装级图形并集**（§1 方法 A ③④）。
2. **`pad.GetSolderMaskExpansion(layer)` 会混入板级设计规则。** 板内副本处于有设计规则的 board 上下文中（本工程母线默认 `0.05 mm`），库封装单独加载时没有该上下文。
   实测：修正前该 API 让 J2/L1/U1/J1 的 60+ 个焊盘全部报出 `50000 nm vs 0` 的"差异"，属于**量测上下文伪差**。改用 `GetLocalSolderMaskMargin()` / `GetLocalSolderPasteMargin()` 后**全部清零**。
3. **边缘连接器的正反面同名脚位在 XY 上重合是正常构造。** `PCIe_x8_mech_x4_active_edge_candidate` 的 A*(B.Cu) 与 B*(F.Cu)、`PCIe_x4_edge_review` 同理；未按铜层过滤时会报出 2.79 / 3.01 mm² 的"重叠"。加入 `IsOnLayer()` 过滤后归零。

---

## 2. A 项：对修复本身的独立复核

### 2.1 A1 — 库重放 ↔ 板内 J2 副本

J2 板上姿态：`(25.3500, 14.0000) rot 90.0°`。

| 检查项 | 修复版（`736fe97`） | 修复前（`736fe97^`） |
| --- | --- | --- |
| 焊盘数量 / 编号集合 | 67 / 67，相等 | 67 / 67，相等 |
| **角度不匹配** | **0** | **67**（每项 delta = 90.000°） |
| 位置不匹配 | 0 | 0 |
| 焊盘签名不匹配（尺寸/形状/属性/层归属/阻焊余量/钢网余量/钻孔/偏移） | **0** | 0 |
| **F.Cu 有效多边形最大对称差** | **0.000000000 mm²**（超阈值焊盘 0 个） | 6.472740040 mm²（超阈值焊盘 **65** 个） |
| 逐层封装图形（F.Paste / F.Fab / F.Courtyard） | **6/6、13/13、4/4，对称差全为 0.000000000 mm²** | 同左（图形层不受焊盘角影响） |

修复前 F.Cu 对称差逐盘序列（前几项）：pad 1 = 6.472740 mm²、pad 10–16 各 0.750000 mm² …；即长轴 90° 错位后，每个信号焊盘与其邻位互换了一段 0.3 × 2.5 mm 的区域。

### 2.2 A2 — pad 5 / pad 7（PER3_N / PER3_P）铜重叠：检出能力验证

| 库版本 | 布尔法（方法 A） | 独立网格法（方法 B，2 µm） | 解析预期 | pad 5 有效多边形 bbox | pad 5 角度 | 角度不匹配 |
| --- | --- | --- | --- | --- | --- | --- |
| **修复版** | **0.000000 mm²** | **0.000000 mm²** | 0.314970 mm² | 1.5500 × 0.3000 mm | 90.0° | **0** |
| **修复前** | **0.314970 mm²** | **0.315000 mm²** | 0.314970 mm² | **0.3000 × 1.5500 mm** | **180.0°** | **67** |

- 修复前实测 `0.314970` 与 lead 报告值**逐位一致**；独立网格法给 `0.315000`，相对偏差 9.5×10⁻⁵，与 2 µm 网格离散化误差（≈ 周长 × 步长）量级相符，两法互证。
- 修复前 pad 5 角度 = `90°(板) + 90°(库误写)` = **180°**，长宽互换（1.5500 × 0.3000 → 0.3000 × 1.5500）正是 90° 偏差的几何指纹。
- **结论：修复消除了"库重放时相邻焊盘互相短接"的机制，且本复核确实具备检出该缺陷的能力。**

### 2.3 A3 — 端固定焊盘 pad 1 / pad 75 与 09-14 整改的一致性

| 焊盘 | 侧 | 层归属（hex） | 局部阻焊余量 | F.Cu bbox | F.Cu 对称差 |
| --- | --- | --- | --- | --- | --- |
| pad 1 | board / lib | `0x03`（F.Cu+F.Mask） | 20000 nm (0.02 mm) 两侧相同 | 2.9249 × 2.3502 mm 两侧相同 | **0.000000000 mm²** |
| pad 75 | board / lib | `0x03` | 20000 nm 两侧相同 | 2.9249 × 2.3500 mm 两侧相同 | **0.000000000 mm²** |

封装级 F.Paste 矩形（本工程 09-14 整改目标）——board 与 lib 各自 6 个，**逐项同尺寸同位置**：

| 沿 X（板上）/mm | 沿 Y（板上）/mm | 数量 | 说明 |
| --- | --- | --- | --- |
| 1.5500 | 0.3000 | 4 | 四个 M.2 触点钢网开口（pad 1、3、73、75 对应） |
| **2.7500** | **1.2000** | 2 | **两个端固定焊盘钢网开口**（板上中心 (22.35, 3.65) / (22.35, 24.35)） |

与 `extracts/end_pad_layers_after_2026-09-14.txt` 的本地坐标口径换算后一致：端固定焊盘矩形 **1.2000（沿长轴 X）× 2.7500（沿宽轴 Y）**，中心 `(±10.3500, −3.0000)`（本地）。**09-14 的三层方向整改在库与板两侧同时保持，未被本次角度修复回退。**

---

## 3. B 项：本地库同类缺陷扩展扫描

覆盖 `libraries/Production.pretty/`（5 个）+ `libraries/Custom.pretty/`（28 个）= **33 个封装**。

### 3.1 B1 — 板内已放置的本地库封装：库重放 ↔ 板内副本

| 库:封装 | 位号 | 角度不匹配 | 位置不匹配 | 签名不匹配 | F.Cu 最大对称差 | 非生产层差异 | 结论 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `Custom:J2_Locating_Hole_1p10mm` | H6 | 0 | 0 | 0 | 0.000000000 | 无 | 等价 |
| `Custom:J2_Locating_Hole_1p60mm` | H7 | 0 | 0 | 0 | 0.000000000 | 无 | 等价 |
| `Custom:M2_2260_standoff_GND_H3` | H3 | 0 | 0 | 0 | 0.000000000 | 无 | 等价 |
| `Custom:M3_NPTH_3.4mm` | H5 | 0 | 0 | 0 | 0.000000000 | 无 | 等价 |
| `Custom:M3_NPTH_3.4mm` | H4 | 0 | 0 | 0 | 0.000000000 | 无 | 等价 |
| `Production:L_CKST0603_7p4x6p6_JLC_C3002639` | **L1** | 0 | 0 | 0 | 0.000000000 | **F.Courtyard 1.519452 mm²** | 见 §3.5 |
| `Production:PCIe_x8_mech_x4_active_edge_candidate` | J1 | 0 | 0 | 0 | 0.000000000 | 无 | 等价 |
| `Production:RT8296AHZSP_SOP8_EP_Option1_JLC_C259730` | **U1** | 0 | 0 | 0 | 0.000000000 | **F.SilkS 0.629633 / F.Fab 1.777824 / F.Courtyard 1.209452 mm²** | 见 §3.5 |
| `Production:UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195` | J2 | 0 | 0 | 0 | 0.000000000 | 无 | 等价 |

**9 个实例的生产层（F.Cu / F.Mask / F.Paste）与焊盘签名全部零差异**——包括位任务点名关注的 J2、U1（降压器 SOP8-EP）、L1（0603）。

### 3.2 B2 — 全部 33 个本地库封装：四姿态同层焊盘互相重叠（放置无关）

| 库:封装 | 最坏重叠 mm² | 姿态 | 层 | 结论 |
| --- | --- | --- | --- | --- |
| `Custom:0603_review_CBOOT` | 0.000000 | — | — | OK |
| `Custom:0603_review_CCOMP` | 0.000000 | — | — | OK |
| `Custom:0603_review_CIN1` | 0.000000 | — | — | OK |
| `Custom:0603_review_CIN2` | 0.000000 | — | — | OK |
| `Custom:0603_review_COUT1` | 0.000000 | — | — | OK |
| `Custom:0603_review_COUT2` | 0.000000 | — | — | OK |
| `Custom:0603_review_CSS` | 0.000000 | — | — | OK |
| `Custom:0603_review_C_M2_1` | 0.000000 | — | — | OK |
| `Custom:0603_review_C_M2_2` | 0.000000 | — | — | OK |
| `Custom:0603_review_C_M2_3` | 0.000000 | — | — | OK |
| `Custom:0603_review_C_M2_4` | 0.000000 | — | — | OK |
| `Custom:0603_review_D_ACT` | 0.000000 | — | — | OK |
| `Custom:0603_review_L1` | 0.000000 | — | — | OK |
| `Custom:0603_review_RCOMP` | 0.000000 | — | — | OK |
| `Custom:0603_review_REN` | 0.000000 | — | — | OK |
| `Custom:0603_review_RFB1` | 0.000000 | — | — | OK |
| `Custom:0603_review_RFB2` | 0.000000 | — | — | OK |
| `Custom:0603_review_R_ACT` | 0.000000 | — | — | OK |
| `Custom:0603_review_R_PEDET` | 0.000000 | — | — | OK |
| `Custom:DXF_NPTH_3mm_H1` | 0.000000 | — | — | OK |
| `Custom:DXF_NPTH_3mm_H2` | 0.000000 | — | — | OK |
| `Custom:J2_Locating_Hole_1p10mm` | 0.000000 | — | — | OK |
| `Custom:J2_Locating_Hole_1p60mm` | 0.000000 | — | — | OK |
| `Custom:M2_2260_standoff_GND_H3` | 0.000000 | — | — | OK |
| `Custom:M2_M_Key_2280_socket_review` | 0.000000 | — | — | OK |
| `Custom:M3_NPTH_3.4mm` | 0.000000 | — | — | OK |
| `Custom:PCIe_x4_edge_review` | 0.000000 | — | — | OK |
| `Custom:SOIC-8-EP_buck_review` | 0.000000 | — | — | OK |
| `Production:L_CKST0603_7p4x6p6_JLC_C3002639` | 0.000000 | — | — | OK |
| `Production:PCIe_x8_mech_x4_active_edge_candidate` | 0.000000 | — | — | OK |
| `Production:RT8296AHZSP_SOP8_EP_Option1_JLC_C259730` | 0.000000 | — | — | OK |
| `Production:TE_1-2199230-5_M2_M-Key_4.2mm_LCSC_C590854` | 0.000000 | — | — | OK |
| `Production:UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195` | **0.010000** | rot0（四姿态同值） | F.Cu | 见 §3.4 |

对照：同一扫描对**修复前**库报出最坏 **0.315060 mm²（pad 67 ↔ pad 69）**，与 pad 5/7 的 0.314970 mm² 同源——都是"相邻焊盘长轴偏 90° 后互相压叠"。

> 姿态列的 `rot0` 是严格大于才替换的平局结果：旋转保持面积，该重叠在 0/90/180/270 四姿态下**恒为 0.010000 mm²**。

### 3.3 B3 — 焊盘相对角分布（静态签名）

| 库:封装 | 焊盘数 | 相对角分布 | 判读 |
| --- | --- | --- | --- |
| `Custom:0603_review_*`（局部）| 2 | `{90°: 2}`：CBOOT / CIN1 / CIN2 / COUT1 / COUT2 / C_M2_1..4 / REN | 两端子元件朝向约定：**两焊盘同角、无阵列**，不构成风险 |
| `Custom:0603_review_*`（局部）| 2 | `{0°: 2}`：CCOMP / CSS / D_ACT / L1 / RCOMP / RFB1 / RFB2 / R_ACT / R_PEDET | 同上 |
| `Custom:DXF_NPTH_3mm_H1` / `H2` | 1 | `{0°: 1}` | — |
| `Custom:J2_Locating_Hole_1p10mm` / `1p60mm` / `M3_NPTH_3.4mm` / `M2_2260_standoff_GND_H3` | 1 | `{0°: 1}` | — |
| `Custom:M2_M_Key_2280_socket_review` | 67 | `{0°: 67}` | 干净 |
| `Custom:PCIe_x4_edge_review` | 64 | `{0°: 64}` | 干净 |
| `Custom:SOIC-8-EP_buck_review` | 9 | `{0°: 9}` | 干净 |
| `Production:L_CKST0603_7p4x6p6_JLC_C3002639` | 2 | `{0°: 2}` | 干净 |
| `Production:PCIe_x8_mech_x4_active_edge_candidate` | 64 | `{0°: 64}` | 干净 |
| `Production:RT8296AHZSP_SOP8_EP_Option1_JLC_C259730` | 9 | `{0°: 9}` | 干净 |
| `Production:TE_1-2199230-5_M2_M-Key_4.2mm_LCSC_C590854` | 71 | `{0°: 71}` | 干净 |
| `Production:UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195` | 67 | `{0°: 67}` | 已修复（修复前为 `{90°: 67}`） |

**结论：本地库中不存在第二个"多脚连接器把板上放置角写进焊盘相对角"的实例。** 全部多脚封装相对角均为 0°；`0603_review_*` 的 90° 是两端子元件朝向约定。

> 局限：B3 是**静态启发式**，单独不能判定角度是否"正确"——只有与板内副本比对（B1）才是判据。B3 的用途是在**没有板内副本**的库封装上筛出可疑项。

### 3.4 非等价项归类（一）：J2 pad 1 ↔ pad 3

| 项 | 值 |
| --- | --- |
| 位置 | `Production:UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195`，F.Cu，pad 1 ↔ pad 3 |
| 重叠面积 | **0.010000 mm²**（= 0.1 × 0.1，四姿态恒等） |
| 网络归属 | 板上 J2 `pad 1 = GND`、`pad 3 = GND` —— **同一网络**，不构成短路 |
| 几何构成 | `pad 1` 是"端固定 + 触点"复合自定义焊盘，F.Cu 由 4 个 `gr_poly` 原语构成，其中相对锚点 `x ∈ [0.3501, 0.6501] mm, y ∈ [−0.775, 0.775] mm` 那一片正是 **pin 3 触点铜**（0.3 × 1.55）；`pad 3`（0.1 × 0.1 锚点、仅 F.Cu、无 F.Mask/F.Paste）中心位于相对 `+0.5001 mm`，**完全落在该原语内部** → 交集 0.1 × 0.1 = 0.010000 mm² |
| 与本次修复的关系 | 临时换回 `736fe97^` 复测，pad 1 ↔ pad 3 重叠**同为 0.010000 mm²** —— 修复前后都存在，既非修复引入、也非修复未覆盖 |
| 制造影响 | `pad 3` 无 F.Mask / F.Paste，不产生独立开窗与钢网开口；其所在位置由 `pad 1` 的开窗与钢网覆盖，pin 3 可焊面积不受影响；同一网络上叠加铜不影响蚀刻/阻焊/钢网数据 |
| **归类** | **非安全相关几何差（同网络冗余焊盘构造特征）；量化影响 = 0** |
| 处理 | **不修改库文件**；仅登记为已知构造特征，供后续替换连接器型号时对照 |

其余 32 个封装：**零重叠**。

### 3.5 非等价项归类（二）：L1 / U1 的非生产层差异

| 项 | 板内副本 | 库文件 | 对称差 | 归类 |
| --- | --- | --- | --- | --- |
| **L1** F.Courtyard | 无（0 个图元） | 矩形 8.0 × 7.2 mm，线宽 0.05 | **1.519452 mm²** | 非生产层差异（板内副本无 courtyard） |
| **U1** F.Courtyard | 无（0 个图元） | 矩形 6.7 × 5.4 mm，线宽 0.05 | **1.209452 mm²** | 同上 |
| **U1** F.Fab | 无 | 矩形 3.9 × 5.0 mm，线宽 0.10 | **1.777824 mm²** | 非生产层差异 |
| **U1** F.SilkS | 无 | 2 条线，线宽 0.12 | **0.629633 mm²** | 非生产层差异（板上 U1 无丝印外形；位号 `U1` 文本存在但 `hide`） |
| L1 / U1 的 **F.Cu / F.Mask / F.Paste** | 与库一致 | — | **0.000000000 mm²** | 生产几何无差异 |

**成因（已用独立查询证实，非量测伪差）**：这是**板级统一做法**，不是库缺陷或 J2 相关缺陷。板内 27 个封装中 **25 个不含任何封装级图形元素**（H3、H4、H5、H6、H7、J1、U1、CSS1、RACT1、DACT1、RPEDET1、CIN1/2、RFB1/2、CCOMP1、CBOOT1、RCOMP1、REN1、COUT1/2、C1..C4 等），L1 仅保留 1 个 F.Fab 矩形，**只有 J2 保留完整图形（F.Paste 6 + F.Fab 13 + F.Courtyard 4）**——与 J2 在 09-14/09-15 两轮整改中从库重新导入的时间线一致。

**量化影响**：

- **生产层**：F.Cu / F.Mask / F.Paste 零差异 → **不影响 JLC 下单数据（Gerber / BOM / CPL）**。
- **DRC 检查能力缺口**：L1 与 U1 的板内副本没有 F.Courtyard（且全板 25/27 个封装都如此），因此 **courtyard 重叠检查对这两个（及那些）元件不生效**——这是"少一层机械保护"，不是几何错误本身。
- **丝印 / Fab**：属文档/装配参考层，A 项与 B1 已确认丝印差异仅存在于 U1，且方向为"板内副本缺图形"。

**归类**：**非安全相关几何差（非生产层：F.Courtyard / F.Fab / F.SilkS）**，铜/阻焊/钢网与焊盘角均无差异。

**建议（供 lead 裁决，本复核未自行修改）**：

1. 若希望恢复 courtyard 保护，可在下一次动板时把 `libraries/Production.pretty` 的 L1/U1 等封装的 F.Courtyard 图形"更新到板"（KiCad：`Update Footprints from Library`，仅勾选图形层），或对全板统一补齐；这属于版图维护动作，**不在本任务授权范围**。
2. 若维持现状，建议在 `docs/tracking/OPEN_ITEMS.md` 记一条已知做法说明（"板内封装副本统一不携带 F.Courtyard/F.Fab/部分 F.SilkS，courtyard 重叠 DRC 不覆盖这些元件"），避免后续复核反复把它当作新发现。
3. 上述两项均**不影响**本轮 J2 焊盘角修复的合格判定。

---

## 4. 复现命令

```bash
cd /home/okabe/Repo/pcie-to-m2

# 修复版
PCIE_M2_KICAD_PYTHON=1 PCIE_M2_KICAD_ROOT=/usr/share/kicad \
PCIE_M2_KICAD_SYMBOLS=/usr/share/kicad/symbols \
python3 docs/reference/m2_j2_land_pattern/extracts/scan_local_library_equivalence_2026-09-15.py \
  > docs/reference/m2_j2_land_pattern/extracts/scan_local_library_after_2026-09-15.txt

# 检出能力验证：库文件换成修复前版本（放 /tmp，不动仓库）
rm -rf /tmp/prefix_pretty && cp -r libraries/Production.pretty /tmp/prefix_pretty
git show 736fe97^:libraries/Production.pretty/UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195.kicad_mod \
  > /tmp/prefix_pretty/UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195.kicad_mod
PCIE_M2_KICAD_PYTHON=1 PCIE_M2_KICAD_ROOT=/usr/share/kicad \
PCIE_M2_KICAD_SYMBOLS=/usr/share/kicad/symbols \
python3 docs/reference/m2_j2_land_pattern/extracts/scan_local_library_equivalence_2026-09-15.py \
  --lib /tmp/prefix_pretty \
  > docs/reference/m2_j2_land_pattern/extracts/scan_local_library_prefix_736fe97parent_2026-09-15.txt
```

检出能力验证采用 **`/tmp` 影子副本 + `--lib` 覆盖**，全程未改写仓库内 `libraries/Production.pretty/`，因此无需"恢复"步骤；执行前后 `git status` 均只显示本任务新增文件。

## 5. 存证文件清单

| 文件 | 内容 |
| --- | --- |
| `extracts/scan_local_library_equivalence_2026-09-15.py` | 本复核独立脚本（方法 A/B/C/D，A1/A2/A3/B1/B2/B3） |
| `extracts/scan_local_library_after_2026-09-15.txt` | 修复版完整原始输出 |
| `extracts/scan_local_library_prefix_736fe97parent_2026-09-15.txt` | 修复前（`736fe97^`）完整原始输出，用于证明检出能力 |

## 6. 残留不确定性与建议

1. **方法 C 的检出边界**：它依赖"角度错位 → 相邻焊盘压叠"这一几何后果。若某封装焊盘短于间距（如 0.3 mm 焊盘配 0.5 mm 间距），90° 错位不产生重叠，方法 C 会漏检。因此对**没有板内副本**的库封装，方法 C 只能证明"未发现重叠型缺陷"，不等价于 B1 的严格判定。本次无板内副本的 2 个封装（`Production:TE_1-2199230-5_M2_M-Key_4.2mm_LCSC_C590854`、`Custom:M2_M_Key_2280_socket_review`）已用 B2 + B3 双筛且生产层参数逐项正常；**若将来启用它们投板，仍应补一次 B1 式板内比对**。
2. **L1 / U1 非生产层差异**：已归类为非安全相关，处理建议见 §3.5，待 lead 裁决。
3. **J2 pad 1 ↔ pad 3**：已归类为同网络冗余焊盘构造特征，无需动作。
4. 本复核只覆盖**几何 / 层归属 / 网络**层面；M.2 引脚到网络的电气映射正确性不在本任务范围（由既有 `audit_external_pinmap` 等审计负责）。

## 7. 边界声明

- 本次复核**未修改任何库文件、原理图、PCB 或脚本**（`tools/verify_j2_library_equivalence.py` 亦未改动），仅新增本报告与 §5 的 3 个存证文件。
- 结论独立于 lead 的实现路径：脚本、比较口径、检出能力验证均为自建；仅把 lead 的 `0.314970 mm²` 作为**对照值**核对，未作为依据。
- 措辞铁律已遵守：本报告不含任务禁止的审查结论字样（已用 `grep` 自查）。

## 8. 项目负责人裁决（lead，2026-09-15）

对 §3.4 / §3.5 两项非等价发现与 §6 残留不确定性逐条裁决如下：

1. **J2 pad 1 ↔ pad 3 重叠 0.010000 mm²（同网络 GND 冗余焊盘）→ 维持现状，不作修改。**
   认定与 §3.4 一致：非安全相关、量化影响为 0（pad 3 无 F.Mask/F.Paste，不产生独立开窗与钢网开口；
   同网络叠加铜不改变蚀刻/阻焊/钢网数据），且与本次 90° 修复无关（修复前后同值）。
   已在 `OPEN_ITEMS.md` 登记为**已知构造特征**，供后续替换连接器型号时对照。

2. **L1 / U1 的非生产层差异（F.Courtyard / F.Fab / 部分 F.SilkS）→ 采纳建议 b：维持现状并登记做法。**
   认定：铜 / 阻焊 / 钢网与焊盘签名零差异，纯非生产层；成因为板级统一做法
   （板内 27 个封装中 25 个不含任何封装级图形，仅 J2 保留完整图形）。
   唯一实质影响是 **courtyard 重叠 DRC 对 L1/U1 等不生效（检查能力缺口）**：
   已在 `OPEN_ITEMS.md` 增加「板内副本统一不携带 F.Courtyard/F.Fab/部分 F.SilkS」的已知做法条目，
   并注明在**下次动板或换封装前**用 `Update Footprints from Library` 补齐图形层（建议 a 作为后续动作），
   避免后续复核反复重复发现同一现象。

3. **无板内副本的 2 个库封装**（`Production:TE_1-2199230-5_M2_M-Key_4.2mm_LCSC_C590854`、
   `Custom:M2_M_Key_2280_socket_review`）→ 采纳 §6.1 限制说明：
   本次以 B2 + B3 双筛（未发现重叠型缺陷、生产层参数正常）**不足以替代 B1 式板内比对**；
   若将来启用其中任一封装投板，**必须先补一次 B1 式「库重放 ↔ 板内副本」比对**，该项已登记。

4. 复核结论采纳：修复后 J2 库重放 ≡ 板内嵌副本（角度/位置/铜多边形零差异、pad 5/7 重叠 0.000000 mm²），
   修复前 0.314970 mm² 由独立脚本与纯 Python 网格法互证（0.315000 mm²，偏差为周长×步长量级），
   检出能力成立；§1.1 三个量测陷阱（`TransformShapeToPolygon` 不按层过滤、
   `GetSolderMaskExpansion` 混入板级规则、边缘连接器正反面同名脚位 XY 重合）已固化，供后续复核复用。

5. 措辞与边界：本节不改变任何几何；全部结论不构成对下游检查的免检，
   记录中不使用「误报 / 放行 / 豁免」表述。
