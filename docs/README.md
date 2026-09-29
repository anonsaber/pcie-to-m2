# 项目文档索引

本文件是 `docs/` 的**唯一入口与目录说明**。仓库根目录的 `README.md` 面向“第一次接触本工程”的读者，只列出主干文档；`docs/` 下的全部文档、取证包和归档在这里登记，避免孤岛文档。

- 本文件**只做索引与命名说明**，不复制正文，也不改变任何文档的结论。
- 文档内容以各文件自身为准；本文件的“用途/状态”仅为定位提示。
- 新增文档请放入下表对应的目录，并同步在本文件登记一行。

## 1. 目录职责与命名对照

| 目录 | 职责 | 典型内容 |
| --- | --- | --- |
| `design/` | 设计规范与设计侧分析 | 电气规格、层叠/布线规则、EDA 兼容规则、遗留设计评估 |
| `mechanical/` | 机械/装配接口 | 板框、支撑柱、M3 孔、2280 打印转接件 |
| `production/` | 制造、装配、下单与电源验证 | BOM、DFM 约束、阻抗要求、下单清单、装配路线、手册、JLC 证据 |
| `verification/` | 独立于正式设计的验证记录 | 仿真/计算记录 |
| `tracking/` | 事项与决策台账 | 未完成事项、已淘汰方案、一致性审查 |
| `reference/` | **取证证据包**（每个子目录一个主题，含原始抽取、截图、脚本） | H3 取证、PEDET 取证、J2 land pattern 取证、原理图一致性整改取证、独立审查答复 |
| `assets/` | 文档引用的可再生产图件 | 人工装配定位图 SVG、转接件 SVG |
| `archive/` | 已废弃或已否决的历史材料 | 见 `archive/README.md` |

> **命名说明（重要）**：`reference/`（单数）是**取证证据包**目录；外部标准/数据手册/连接器/器件资料的**参考矩阵**是根目录文件 `REFERENCE_MATRIX.md`。历史上曾存在近似同名的 `references/` 目录，已于 2026-09-15 合并撤销，避免单复数混淆。
>
> `reference/` 下的子目录是**证据包**：正文报告可以补充日期化注记，但原始抽取（`extracts/*.txt`、截图、`vendor/`）不得改写。

## 2. 建议阅读顺序

1. `../README.md` — 工程概览、规格、正式文件入口。
2. `design/DESIGN.md` — 电气设计规格与验收条件。
3. `design/LAYOUT.md` — 层叠、阻抗、差分对与布线规则。
4. `production/PRODUCTION.md` + `tracking/OPEN_ITEMS.md` — 当前生产就绪度与阻塞项。
5. `production/JLC_ORDER_CHECKLIST.md` — 实际下单参数。
6. 需要追溯某个结论时，按第 3 节的索引进入对应取证包或归档。

## 3. 文件索引

### design/

| 文件 | 用途 |
| --- | --- |
| `DESIGN.md` | 电气设计规格、机械约束、PCIe/M.2 引脚映射、供电预算、验收条件。 |
| `LAYOUT.md` | 层叠、阻抗、差分对、回流路径、布线、DRC 与 J1/DXF 同步规则。 |
| `EDA_INTEROPERABILITY_RULES.md` | 位号与对象命名、机械/电气对象分离、制造层表达、跨 EDA 导入与证据化规则。 |
| `REFERENCE_PLANE_CONTINUITY_EVALUATION.md` | 整改③遗留项（PET3 F.Cu 跨越 In1.Cu `/+12V`）的三方案评估与推荐，含未收敛说明。 |

### mechanical/

| 文件 | 用途 |
| --- | --- |
| `M2_2260_TO_2280_ADAPTER.md` | 99.3 mm 板框、2260 支撑、两个 M3 孔与 2280 打印转接件的尺寸接口。 |

### production/

| 文件 | 用途 |
| --- | --- |
| `PRODUCTION.md` | 嘉立创制造方案、生产就绪度、BOM/CPL、Gerber、金手指与下单前检查。 |
| `BOM.md` | 当前正式 BOM、Buck 电源设计、封装核对、JLC/LCSC 采购策略与风险。 |
| `BOM_CROSSCHECK.md` | 全板元件四源（原理图/PCB/BOM/下单预览）交叉核对表。 |
| `IMPEDANCE_REQUIREMENTS.md` | 受控阻抗要求的几何与层叠口径。 |
| `JLC_DFM_CONSTRAINTS.md` | 嘉立创 DFM 生产约束（线宽/间距/孔径/外形等）。 |
| `JLC_ORDER_CHECKLIST.md` | 实际下单参数、优惠券条件、四层 Gerber 映射、禁止替代规则、最终提交前检查。 |
| `JLC_CN_EVIDENCE.md` | 嘉立创国内站元件/工艺证据、逐料号参数、J1 人工确认问题与首板边界。 |
| `J1_BEVEL_REQUIREMENTS.md` | J1 金手指斜边与禁铜要求及本次首板的取舍。 |
| `GOLDFINGER_DRC_VS_DFM_EVIDENCE.md` | 金手指「板边间距」：立创EDA DRC 告警与嘉立创 DFM 接受的证据边界。 |
| `EASYEDA_DRC_GOLDFINGER_EVIDENCE.md` | 立创EDA / EasyEDA 侧「铜到板边」告警与嘉立创工艺接受证据。 |
| `EXPORT_GUIDELINES.md` | 导出规范：KiCad → 立创EDA专业版（.epro）。 |
| `ASSEMBLY_ROUTES.md` | 首板装配两条技术路线、在线检查结果与各自 PASS 条件。 |
| `HAND_ASSEMBLY_MANUAL.md` | 可直接交给焊接人员的首板人工装配手册（定位图、极性、DNP、首次上电检查）。 |
| `POWER_VALIDATION.md` | 电源架构、理论计算、原型测试计划、实测数据与验证结论。 |

### verification/

| 文件 | 用途 |
| --- | --- |
| `ELECTRICAL_SIMULATION_2026-09-03.md` | 可复现的 RT8296A 平均模型、PCIe Gen3 参数分析及不能替代的验证项目。 |

### tracking/

| 文件 | 用途 |
| --- | --- |
| `OPEN_ITEMS.md` | 首板下单阻塞项与首板后量产验证关卡的单一清单。 |
| `REJECTED_OPTIONS.md` | 已淘汰、替换、拒绝和未进入正式设计的历史方案及其影响。 |
| `SCHEMATIC_PARITY_REVIEW.md` | 原理图/PCB 网络交叉检查、PCB-only 对象与元数据差异记录。 |

### reference/（取证证据包）

| 文件 | 用途 |
| --- | --- |
| `README.md` | 本命名空间说明：证据包构成与不可改写约定。 |
| `h3_2260_mount_forensics/README.md` | H3（2260 尾部固定孔）纵向位置取证：`(85.10,14)` 权威口径的证据链。 |
| `m2_pin69_pedet/PEDET_forensics_report.md` | Pin 69 PEDET 方向与端接责任的取证裁决（模块侧必须贴装 `RPEDET1`）。 |
| `m2_j2_land_pattern/J2_end_pad_land_pattern_check.md` | J2 端固定焊盘 land pattern 查证与「焊盘方向」归因修正。 |
| `m2_j2_land_pattern/J2_end_fix_pad_orientation_recheck_2026-09-14.md` | 同源内部比较法复测报告。 |
| `m2_j2_land_pattern/J2_library_pad_angle_fix_2026-09-15.md` | J2 封装库焊盘角 90° 冗余旋转的发现与修复。 |
| `m2_j2_land_pattern/J2_library_scan_2026-09-15.md` | 上述修复的独立复核 + 本地库同类缺陷扩展扫描。 |
| `m2_j2_land_pattern/umax_vector_landpattern_request.md` | UMAX 矢量推荐 land pattern 索取稿（草稿，未发出）。 |
| `schematic_parity_fix/SCHEMATIC_PARITY_FIX_2026-09-15.md` | 整改⑨：原理图一致性 170 项按 KiCad 规范修复的完整记录与复现脚本。 |
| `independent_review_response/REPORT_TO_FIX_STATUS.md` | 独立审查报告 ↔ 修复状态对照总表（终版 2026-09-14）。 |
| `external_audit_round4/README.md` | 第四轮外部审核（4 条）的证据落盘：51 条 DRC 原始输出、板内↔官方库焊盘比对、courtyard 尺寸建议。 |
| `external_audit_round4/PLAN_A_courtyard_2026-09-15.md` | 预案 A：为 26 个缺 `F.CrtYd` 的封装补 courtyard（含 H6/H7↔J2 冲突的三条处理路径）。**已于 2026-09-15 执行**，见 `RESULT_A_...`。 |
| `external_audit_round4/RESULT_A_courtyard_2026-09-15.md` | 整改⑪结果：补 courtyard 的做法/逐位号口径表、A-1 例外登记、V1–V8 结论、回滚。 |
| `external_audit_round4/PLAN_B_library_refs_2026-09-15.md` | 预案 B：18 个无源器件的库引用核对与改指可行性（**未执行**，按负责人裁决只记录待定）。 |
| `external_audit_round4/PLAN_C_clkreq_note_2026-09-15.md` | 预案 C：`CLKREQ#` 原理图注记的建议替换文本。**已于 2026-09-15 执行**，见 `RESULT_C_...`。 |
| `external_audit_round4/RESULT_C_clkreq_note_2026-09-15.md` | 整改⑫结果：注记改前/改后文字、所选版本、C-V1–C-V7 逐条结论。 |
| `external_audit_round4/EXTERNAL_AUDIT_RETROSPECTIVE_2026-09-16.md` | 红队式外部审计复盘：本次审计暴露的文档滞后、门禁缺口、生产 Gerber 影响面，以及可沉淀的审计优点与流程动作。 |
| `external_audit_round4/CHECKSUMS_datasheets_2026-09-16.md` | `datasheet/` 与 `datasheets/` 双目录 PDF 的 sha256 登记；3 份重复副本识别；**2026-09-16 合并执行记录**（保留复数 `datasheets/` 为唯一目录，单数目录已删除）。 |
| `external_audit_round4/RESPONSE_RPEDET1_2026-09-15.md` | 致审核方：关于 `RPEDET1` 是否可精简的**书面答复**（结论：维持必须贴装）。**自包含**——可直接转交，不含任何内部路径引用，仅援引可独立获取的公开出处（PCI-SIG 规范、congatec AN43 公开 PDF）。 |
| `external_audit_round5/README.md` | 第五轮外部独立审计（2026-09-16，可小批打样 + 3 项条件）：文件索引、措辞边界、验证命令环境。 |
| `external_audit_round5/RESULT_SMD_ATTR_2026-09-16.md` | ① 20 贴装器件补 SMD 属性的方法/验收表/回滚（commit `7a15438`，lead 独立复验 SMD=21/TH=0/EXCL=6）。 |
| `external_audit_round5/RESPONSE_ROUND5_2026-09-16.md` | 致审核方：第五轮**书面答复**（自包含、零内部路径）——3 项注意点（SMD 属性/线宽同步/18 封装入库）落实情况 + 15 门独立复跑 + 量产验证边界（3A 温升、负载跳变、枚举传输待板实测）。 |
| `external_audit_round6/README.md` | 第六轮外部独立审计（2026-09-16）：文件索引。 |
| `external_audit_round6/RESPONSE_ROUND6_2026-09-16.md` | 致审核方：第六轮**书面答复**——该轮**未通过签署**（L1/CSS1 本体重叠 + courtyard 过小 + 第五轮③漏项），含三项整改提交链、16 门独立复跑、Gerber 零漂移证据。 |
| `external_audit_round6/RESULT_SIXTH_2026-09-16.md` | 第六轮整改结果与验收数据（含第 16 号门 `audit_body_envelope` 注册）。 |
| `external_audit_round7/README.md` | 第七轮外部独立审计（2026-09-17）：文件索引。 |
| `external_audit_round7/RESPONSE_ROUND7_2026-09-17.md` | 致审核方：第七轮**书面答复**——三项指控裁定（CPL 缓存 / courtyard 真缺陷已修 / BOM 名已合规）+ 交付基线 + 放行判定。 |
| `external_audit_round7/RESULT_SEVENTH_2026-09-17.md` | 第七轮三项整改结果与验收数据。 |
| `external_audit_round9/README.md` | **第八轮（2026-09-22）与第九轮（2026-09-28）外部独立审计**：文件索引、5 项指控裁定速查表、关键结论、复现命令。 |
| `external_audit_round9/RESPONSE_JLC_EIGHTH_NINTH_ROUND_2026-09-22.md` | 致审核方：第八+九轮**书面答复**（自包含、零内部路径）——**第九轮不主张签署完整打样**；R9-① 经节点法复算为**真实设计余量问题**（3 A 在触点电阻 → 0 的极限下触及 9 针拓扑的物理上限）；含 0.5 A 归属层级取证、决策树、提交对照表。文首勘误已标明该上限结论**仅在 r_c = 0 边界下成立**；R9-① 已整改（commit `3e5088f`，双馈入落地后峰值单针 91.2%）。 |
| `external_audit_round9/umax_contact_current_inquiry_2026-09-28.md` | 向 UMAXCONN 索取接触电阻与单针额定电流的**邮件草稿（未发出，是否发出由项目负责人决定）**，中英双语 + 决策树。 |

### assets/

| 文件 | 用途 |
| --- | --- |
| `assembly/PCIe_to_M2_HAND_ASSEMBLY_OVERVIEW.svg` | 人工装配总览定位图。 |
| `assembly/PCIe_to_M2_HAND_ASSEMBLY_POWER_DETAIL.svg` | 电源区装配细节图。 |
| `assembly/PCIe_to_M2_HAND_ASSEMBLY_CONNECTOR_DETAIL.svg` | 连接器区装配细节图。 |
| `mechanical/m2_2260_to_2280_adapter.svg` | 2280 打印转接件尺寸图。 |

### 根目录文件

| 文件 | 用途 |
| --- | --- |
| `README.md` | 本文件：文档总入口、目录职责、阅读顺序与完整索引。 |
| `REFERENCE_MATRIX.md` | 外部标准、数据手册、连接器、器件和制造资料的参考矩阵。 |

## 4. 归档与不可变更约定

归档内容见 `archive/README.md`，其中：

- `archive/abandoned_routes/`：**实践过但被弃用的路线**及其历史证据；
- `archive/declined_optimizations/`：**已评估但决定不实施**的优化。

约定：

1. **归档不得作为当前生产输入。** 任何归档结论若要重新启用，须以当前设计重新验证并新增记录。
2. **原始证据不可改写。** `reference/**/extracts/`、`reference/**/screenshots/`、`reference/**/vendor/` 与 `archive/**/assets/` 是原始抽取/截图/厂商文件；如发现其中数值已被后续结论取代，应在报告正文追加**日期化注记**，不修改原始件。
3. **历史数值不回溯改写。** 已被取代的坐标、线宽、阻抗档位等，在历史报告中原样保留，另加日期化注记说明当前口径。
4. 本工程中“已整改/已收敛”只以 `tracking/OPEN_ITEMS.md` 与对应取证包为准；本索引不构成结论。
