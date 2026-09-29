# 项目文档索引

本文件是 `docs/` 的**唯一入口与目录说明**。仓库根目录的 `README.md` 面向"第一次接触本工程"的读者，只列出主干文档；`docs/` 下的全部文档在下方索引中登记。

- 本文件**只做索引与命名说明**，不复制正文，也不改变任何文档的结论。
- 文档内容以各文件自身为准。
- 新增文档请放入下表对应的目录，并同步在本文件登记一行。

---

## 1. 当前活跃文档（12 个文件）

### 根目录

| 文件 | 用途 |
| --- | --- |
| `README.md` | **本文件**：文档总入口、目录职责、阅读顺序与完整索引。 |
| `CHANGELOG.md` | **变更记录**：日期 + 序号 + 标题，记录关键决策、变更和调研结论。 |
| `DOC_CLASSIFICATION.md` | **文档分类清单**：所有文档的活跃/归档/待合并/待删除状态。 |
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

## 2. 归档内容

归档内容见 `archive/README.md`，按以下子目录组织：

| 目录 | 内容 |
| --- | --- |
| `archive/abandoned_routes/` | 已弃用的路线（JLC 1080 CAM、机械修剪）及其历史证据 |
| `archive/declined_optimizations/` | 已评估但决定不实施的优化（SW 节点、RPEDET1） |
| `archive/completed_plans/` | 已完成的计划（R9 J2 双馈电、电气仿真） |
| `archive/design_references/` | 已合并的设计参考（LAYOUT、EDA 互操作规则、参考面评估、2280 转接件） |
| `archive/production_references/` | 已合并的生产参考（13 个文件：BOM 交叉核对、阻抗、DFM、金手指、装配等） |
| `archive/external_audits/` | 5 轮外部审计原始文档（round4/5/6/7/9，27 个文件） |

---

## 3. 建议阅读顺序

1. `../README.md` — 工程概览、规格、正式文件入口。
2. `CHANGELOG.md` — 查看最新变更和关键决策。
3. `design/DESIGN.md` — 电气设计规格与验收条件。
4. `tracking/OPEN_ITEMS.md` — 当前阻塞项与验证关卡。
5. `production/JLC_ORDER_CHECKLIST.md` — 实际下单参数。
6. 需要追溯某个结论时，查看 `REFERENCE_CONNECTOR.md` 或 `REFERENCE_SCHEMATIC.md`。
7. 需要了解历史审计结论，查看 `AUDIT_HISTORY.md`。

---

## 4. 命名约定与归档规则

### 目录职责

| 目录 | 职责 |
| --- | --- |
| `design/` | 设计规范（当前活跃：DESIGN.md） |
| `production/` | 制造与下单（当前活跃：3 个文件） |
| `tracking/` | 事项台账（当前活跃：OPEN_ITEMS.md） |
| `archive/` | 历史材料，按子目录分类 |

### 归档约定

1. **归档不得作为当前生产输入。** 归档结论若要重新启用，须以当前设计重新验证。
2. **原始证据不可改写。** `archive/**/extracts/`、`archive/**/screenshots/`、`archive/**/vendor/` 是原始抽取/截图/厂商文件。
3. **历史数值不回溯改写。** 已被取代的坐标、线宽等，在历史报告中原样保留，另加日期化注记。
4. 本工程中"已整改/已收敛"只以 `tracking/OPEN_ITEMS.md` 为准。

### 参考矩阵

外部标准/数据手册/连接器/器件资料的**参考矩阵**是根目录文件 `REFERENCE_MATRIX.md`。
连接器取证汇总在 `REFERENCE_CONNECTOR.md`，原理图一致性取证汇总在 `REFERENCE_SCHEMATIC.md`。

---

## 5. 目录结构概览

```
docs/
├── README.md              ← 本文件
├── CHANGELOG.md           ← 变更记录
├── DOC_CLASSIFICATION.md  ← 文档分类清单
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
├── assets/
│   ├── assembly/         ← 人工装配定位图 SVG
│   └── mechanical/       ← 转接件尺寸图 SVG
└── archive/              ← 历史材料（7 个子目录）
```
