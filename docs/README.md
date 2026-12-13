# 项目文档索引

本文件是 `docs/` 的**唯一入口与目录说明**。仓库根目录的 `README.md` 面向"第一次接触本工程"的读者，只列出主干文档；`docs/` 下的全部文档在下方索引中登记。

- 本文件**只做索引与命名说明**，不复制正文，也不改变任何文档的结论。
- 文档内容以各文件自身为准。
- 新增文档请放入下表对应的目录，并同步在本文件登记一行。

---

## 1. 当前活跃文档（18 个文件）

### 根目录

| 文件 | 用途 |
| --- | --- |
| `README.md` | **本文件**：文档总入口、目录职责、阅读顺序与完整索引。 |
| `CHANGELOG.md` | **变更记录**：日期 + 序号 + 标题，记录关键决策、变更和调研结论。 |
| `AUDIT_HISTORY.md` | **外部审计历史**：合并 6 轮审计（round4/5/6/7/9/10）的关键发现、决策和提交链。 |
| `REFERENCE_MATRIX.md` | 外部标准、数据手册、连接器、器件和制造资料的参考矩阵。 |
| `REFERENCE_CONNECTOR.md` | **连接器取证汇总**：H3 2260 挂载、J2 land pattern、PEDET 方向、J2 库修复。 |
| `REFERENCE_SCHEMATIC.md` | **原理图一致性取证汇总**：parity 修复（170→0）、独立审查报告对照。 |
| `PRE_TWEAK_AUDIT_2026-12-13.md` | **微调前静态审计与真 KiCad 10 CI 核验**：`kicad-tools` + `kicad-happy` 清扫式 P0/P1/P2 清单与 GitHub Actions KiCad 10.0.6 实测结果。 |

### design/

| 文件 | 用途 |
| --- | --- |
| `DESIGN.md` | 电气设计规格、机械约束、PCIe/M.2 引脚映射、供电预算、验收条件。 |

### production/

| 文件 | 用途 |
| --- | --- |
| `PRODUCTION.md` | 嘉立创制造方案、生产就绪度、BOM/CPL、Gerber、金手指与下单前检查。 |
| `BOM.md` | 当前正式 BOM、Buck 电源设计、封装核对、JLC/LCSC 采购策略与风险。 |
| `JLC_ORDER_CHECKLIST.md` | 实际下单参数、优惠券条件、四层 Gerber 映射、禁止替代规则。 |
| `IMPEDANCE_REQUIREMENTS.md` | 受控阻抗要求：层叠（`JLC04161H-3313`）、板厚、铜厚、线宽与公差。 |
| `BOARD_DATA.md` | 首板制造数据清单：从工程文件提取的全部下单硬数据（板框、层叠、阻抗、BOM/CPL、钻孔、电源值、门禁状态）。 |
| `HAND_ASSEMBLY_MANUAL.md` | **首板人工焊接手册**：可交付焊接人员的操作文件（21 个位号逐项装配表、DNP/`CP` 禁止规则、焊接能力要求、检查与首次上电流程、签核表）。 |
| `TOP_EDGE_PANEL_PLAN.md` | **顶部工艺边方案**：路线 A 顶部单边 32 mm 工艺边几何（定位孔、MARK、38.5 mm 邮票孔分板槽）与五项 PASS 门禁。 |
| `JLC_CN_EVIDENCE.md` | 嘉立创国内站元件与工艺核验的原始依据索引。 |
| `JLC_CN_REVIEW_2026-11-06.md` | 嘉立创国内站 DFM 复验、SMT 实时报价与订单草稿核验记录（持续追加）。 |

### tracking/

| 文件 | 用途 |
| --- | --- |
| `OPEN_ITEMS.md` | 首板下单阻塞项与首板后量产验证关卡的单一清单。 |

---

## 2. 建议阅读顺序

1. `../README.md` — 工程概览、规格、正式文件入口。
2. `CHANGELOG.md` — 查看最新变更和关键决策。
3. `design/DESIGN.md` — 电气设计规格与验收条件。
4. `tracking/OPEN_ITEMS.md` — 当前阻塞项与验证关卡。
5. `production/JLC_ORDER_CHECKLIST.md` — 实际下单参数。
6. `production/HAND_ASSEMBLY_MANUAL.md` — Route B 手工装配首板时交给焊接人员的操作文件。
7. 需要追溯某个结论时，查看 `REFERENCE_CONNECTOR.md` 或 `REFERENCE_SCHEMATIC.md`。
8. 需要了解历史审计结论，查看 `AUDIT_HISTORY.md`。

---

## 3. 命名约定

### 目录职责

| 目录 | 职责 |
| --- | --- |
| `design/` | 设计规范（当前活跃：DESIGN.md） |
| `production/` | 制造与下单（当前活跃：9 个文件） |
| `tracking/` | 事项台账（当前活跃：OPEN_ITEMS.md） |

### 参考矩阵

外部标准/数据手册/连接器/器件资料的**参考矩阵**是根目录文件 `REFERENCE_MATRIX.md`。
连接器取证汇总在 `REFERENCE_CONNECTOR.md`，原理图一致性取证汇总在 `REFERENCE_SCHEMATIC.md`。

### 文档维护规则

1. **结论以当前文档为准。** 已被取代的坐标、线宽等，在当前文档中更新，不保留历史数值。
2. **关键决策记录在 CHANGELOG.md。** 格式：日期 + 序号 + 标题。
3. **审计发现提炼到 AUDIT_HISTORY.md。** 原始取证文档已归档至 git 历史。
4. **工程状态以 `tracking/OPEN_ITEMS.md` 为准。**
5. **取证结论固化在 REFERENCE_CONNECTOR.md 和 REFERENCE_SCHEMATIC.md。** 原始证据可通过 git 历史追溯。
6. **原始证据脚本和提取数据已归档。** 不在 `docs/` 目录内，通过 `git log --oneline` 追溯。

---

## 4. 目录结构概览

```
docs/
├── README.md              ← 本文件
├── CHANGELOG.md           ← 变更记录
├── AUDIT_HISTORY.md       ← 审计历史汇总
├── REFERENCE_MATRIX.md    ← 外部参考矩阵
├── REFERENCE_CONNECTOR.md ← 连接器取证汇总
├── REFERENCE_SCHEMATIC.md ← 原理图一致性取证汇总
├── PRE_TWEAK_AUDIT_2026-12-13.md ← 微调前静态审计与 KiCad 10 CI 核验
├── design/
│   └── DESIGN.md
├── production/
│   ├── PRODUCTION.md
│   ├── BOM.md
│   ├── JLC_ORDER_CHECKLIST.md
│   ├── IMPEDANCE_REQUIREMENTS.md
│   ├── BOARD_DATA.md
│   ├── HAND_ASSEMBLY_MANUAL.md
│   ├── TOP_EDGE_PANEL_PLAN.md
│   ├── JLC_CN_EVIDENCE.md
│   └── JLC_CN_REVIEW_2026-11-06.md
├── tracking/
│   └── OPEN_ITEMS.md
└── assets/
    ├── assembly/         ← 人工装配定位图 SVG
    ├── dfm/              ← 嘉立创在线 DFM / SMT 截图归档
    └── mechanical/       ← 转接件尺寸图 SVG
```
