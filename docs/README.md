# 项目文档索引

本文件是 `docs/` 的**唯一入口与目录说明**。仓库根目录的 `README.md` 面向"第一次接触本工程"的读者，只列出主干文档；`docs/` 下的全部文档在下方索引中登记。

- 本文件**只做索引与命名说明**，不复制正文，也不改变任何文档的结论。
- 文档内容以各文件自身为准。
- 新增文档请放入下表对应的目录，并同步在本文件登记一行。

---

## 1. 当前活跃文档（11 个文件）

### 根目录

| 文件 | 用途 |
| --- | --- |
| `README.md` | **本文件**：文档总入口、目录职责、阅读顺序与完整索引。 |
| `CHANGELOG.md` | **变更记录**：日期 + 序号 + 标题，记录关键决策、变更和调研结论。 |
| `AUDIT_HISTORY.md` | **外部审计历史**：合并 9 轮审计的关键发现、决策和提交链。 |
| `REFERENCE_MATRIX.md` | 外部标准、数据手册、连接器、器件和制造资料的参考矩阵。 |
| `REFERENCE_CONNECTOR.md` | **连接器取证汇总**：H3 2260 挂载、J2 land pattern、PEDET 方向、J2 库修复。 |
| `REFERENCE_SCHEMATIC.md` | **原理图一致性取证汇总**：parity 修复（170→0）、独立审查报告对照。 |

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
6. 需要追溯某个结论时，查看 `REFERENCE_CONNECTOR.md` 或 `REFERENCE_SCHEMATIC.md`。
7. 需要了解历史审计结论，查看 `AUDIT_HISTORY.md`。

---

## 3. 命名约定

### 目录职责

| 目录 | 职责 |
| --- | --- |
| `design/` | 设计规范（当前活跃：DESIGN.md） |
| `production/` | 制造与下单（当前活跃：3 个文件） |
| `tracking/` | 事项台账（当前活跃：OPEN_ITEMS.md） |
| `reference/` | 取证包原始证据（连接器、原理图、审计等） |
| `archive/` | 归档文档（废弃路线、已拒绝优化、已完成计划等） |

### 参考矩阵

外部标准/数据手册/连接器/器件资料的**参考矩阵**是根目录文件 `REFERENCE_MATRIX.md`。
连接器取证汇总在 `REFERENCE_CONNECTOR.md`，原理图一致性取证汇总在 `REFERENCE_SCHEMATIC.md`。

### 文档维护规则

1. **结论以当前文档为准。** 已被取代的坐标、线宽等，在当前文档中更新，不保留历史数值。
2. **关键决策记录在 CHANGELOG.md。** 格式：日期 + 序号 + 标题。
3. **审计发现提炼到 AUDIT_HISTORY.md。** 同时保留原始审计文档在 `reference/` 目录。
4. **工程状态以 `tracking/OPEN_ITEMS.md` 为准。**
5. **取证包原始证据保留在 `reference/` 目录。** 包含截图、PDF、提取文本等原始材料。
6. **归档文档保留在 `archive/` 目录。** 包含废弃路线、已拒绝优化、已完成计划等。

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
├── design/
│   └── DESIGN.md
├── production/
│   ├── PRODUCTION.md
│   ├── BOM.md
│   └── JLC_ORDER_CHECKLIST.md
├── tracking/
│   └── OPEN_ITEMS.md
├── reference/             ← 取证包原始证据
│   ├── m2_j2_land_pattern/
│   ├── m2_pin69_pedet/
│   ├── h3_2260_mount_forensics/
│   ├── external_audit_round4/
│   ├── external_audit_round5/
│   ├── external_audit_round6/
│   ├── external_audit_round7/
│   ├── external_audit_round9/
│   └── sch_parity_fix/
├── archive/               ← 归档文档
│   ├── abandoned_routes/
│   ├── declined_optimizations/
│   ├── completed_plans/
│   ├── design_references/
│   ├── production_references/
│   ├── external_audits/
│   └── verification_notes/
└── assets/
    ├── assembly/         ← 人工装配定位图 SVG
    └── mechanical/       ← 转接件尺寸图 SVG
```
