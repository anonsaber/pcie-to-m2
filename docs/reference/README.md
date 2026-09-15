# reference/ —— 取证证据包命名空间

本目录存放**取证证据包（evidence packets）**：每份结论的原始依据、抽取输出、截图、厂商文件与可复现脚本，按主题各占一个子目录。

> **命名注意**：本目录名是 `reference/`（单数），指的是「取证/溯源材料的集合」，**不是**外部资料参考矩阵。外部标准、数据手册、连接器、器件和制造资料的参考矩阵是仓库 `docs/REFERENCE_MATRIX.md`。历史上曾存在近似同名的 `docs/references/` 目录，已于 2026-09-15 合并撤销，避免单复数混淆。

## 证据包

| 子目录 | 主题 | 主报告 |
| --- | --- | --- |
| `h3_2260_mount_forensics/` | H3（2260 尾部固定孔）纵向位置 `(85.10,14)` 的厂商文字层证据链 | `README.md` |
| `m2_pin69_pedet/` | M.2 Pin 69 PEDET 的方向与端接责任裁决 | `PEDET_forensics_report.md` |
| `m2_j2_land_pattern/` | J2 端固定焊盘 land pattern 查证、方向归因修正与库焊盘角修复 | `J2_end_pad_land_pattern_check.md` 等 |
| `schematic_parity_fix/` | 整改⑨原理图一致性 170 项修复与复现脚本 | `SCHEMATIC_PARITY_FIX_2026-09-15.md` |
| `independent_review_response/` | 独立审查报告 ↔ 修复状态对照总表（终版） | `REPORT_TO_FIX_STATUS.md` |
| `external_audit_round4/` | 第四轮外部审核 4 条的评估证据与待裁决项预案（**含 `PLAN_A/B/C`，均未执行**） | `README.md` |

## 证据包内部约定

- `extracts/`、`screenshots/`、`vendor/` 中的内容是**原始抽取输出、截图与厂商文件**，**不得改写**。若其中数值已被后续结论取代，应在报告正文追加**日期化注记**。
- 报告正文（各证据包根下的 `*.md`）可以追加日期化注记或修正链接，但不得删改既有实测数据与结论依据。
- 每个证据包应能从 `docs/tracking/OPEN_ITEMS.md` 或 `docs/production/**` 中被引用；发现孤岛证据包请在本表登记或在 `docs/README.md` 补链接。
