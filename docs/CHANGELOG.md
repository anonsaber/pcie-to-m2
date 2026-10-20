# Changelog

本项目变更记录。格式：日期 + 序号 + 标题。

---

## 2026-10-20 - #16 - 高速长度审计补结论行与量级阈值（由「恒 PASS」改为可失败的门禁）

### 问题

`tools/audit_high_speed_lengths.py` 是注册门禁之一（`generate_manufacturing_preview.py`
的 `AUDITS` 元组），但**只输出长度表、没有 PASS/FAIL 结论行、没有阈值、恒 `exit=0`**。
后果是它事实上不构成门禁：任何靠结论行（机械扫描）或退出码判定的自动化都读不到结论，
布线回归也不会让打包器中止。复核时该脚本的 `checks/audit_high_speed_lengths.txt`
因此被计为 PASS=0，实际数据其实全在（最大对内偏斜 `0.000008 mm`）。这是**门禁措辞与
覆盖范围的完善，不是设计缺陷**：长度与偏斜数值自始正确。

### 变更

- `tools/audit_high_speed_lengths.py` 新增 `SKEW_TOL_MM = 0.001`，表后追加两行：
  阈值声明行 + `Result: **PASS/FAIL**` 结论行。超限即 `exit=1` 并逐对列出偏差；
  某对 P/N 铜长均为 0 mm（未布线）同样 FAIL（fail-closed，AGENTS.md §6.3）。
- **阈值来源与前后值（AGENTS.md §6.4）**：
  - 改前：无阈值、无结论行、恒 `exit=0` —— 该门禁不可能失败。
  - 改后：最大对内 P/N 铜长偏斜 ≤ `0.001 mm`，超限 `exit=1`。
  - 取值依据：直接复用仓库内**已存在且已验证**的同名量级锁
    `tools/audit_document_drift.py` 的 `SKEW_TOL_MM = 0.001`（AGENTS.md §2.6 先搜仓库再重推、
    §4.4 量级锁而非小数精确锁）。两锁分工见 `docs/design/DESIGN.md §5.5`。
  - **无既有问题被掩盖**：实测最大偏斜 `0.000008 mm`，比新阈值低三个数量级，
    新阈值不会放行任何现状下未报的问题；两把锁容差相同，不存在松紧倒挂。
- `docs/design/DESIGN.md §5.5` 的「P/N 偏差」段落改为并列两道锁，并写明新阈值
  与它此前不存在的事实（AGENTS.md §4.3 锁定值必须文档化）。9 个逐对锁定数值一字未动。

### 验证

- 表体逐字节不变：`tools/audit_document_drift.py` 的表格行正则（第 4 列取偏斜）与
  `tools/analyze_pcie_gen3_channel.py` 的 `ROW.fullmatch` 均不受影响——结论行是表后
  追加的非表格行，不参与行匹配。
- 复跑 `audit_high_speed_lengths.py`：**PASS**（9 对实测），`exit=0`。
- FAIL 路径实测（临时把阈值压到 `1e-9 mm`，不改动任何设计或脚本文件）：
  输出 9 条逐对明细 + `Result: **FAIL**`，`main()` 返回 `1`，`sys.exit(main())` 生效。
- 复跑 `audit_document_drift.py`：**PASS**（9 checks executed）。
- 复跑声明类门禁：`audit_announce_invariants` **PASS**（6 份声明）、
  `audit_announce_modification` **PASS**（与基线一致）、
  `audit_manufacturing_claims` **PASS**（35 checks executed）。

### 范围

只改 1 个工具脚本 + 2 个文档段落；未改任何设计（无元件移动、无铺铜重铺）、
未改 AUDITS 元组注册（该脚本本已注册，只是这次它第一次真的能失败）、
未改任何锁定偏斜数值、未动其它门禁的阈值。

---

## 2026-10-20 - #15 - 补齐 PRODUCTION.md §6 残留的距离标注旧值 0.800 mm

#14 同步 38.5 mm 结论时，`PRODUCTION.md §6` 路线 A 放行条件里漏了一处引用：仍写着
「第 2 项图纸半边已完成，距离标注 **0.800 mm** ≥ 0.5 mm」。0.800 mm 是首轮测量到
`y=38` 板边的历史值，#13 已废止。该句不在 claim gate 的必查字面量内，所以门禁报 PASS
却没抓住它——门禁 PASS 只覆盖它声明检查的字面量集合，不等于文档全量无陈旧值。

- `docs/production/PRODUCTION.md:210` 改为引用 §3.2.1 现值：F/B **0.9000 mm** /
  In1-2 **0.7005 mm** ≥ 0.5 mm，并显式标注旧 0.800 mm 已废止。保留 `路线 A 保持
  BLOCKED`、0/5 完成度、「第 2 项图纸半边已完成」、「备份线路随时可下单」。
- 门禁复跑：claim **PASS**（35 executed / 0 skipped）、drift **PASS**（9 对全部一致）。
- 未改任何设计：无元件移动、无铺铜重铺、锯线位置 `Y=−0.5` 与 `≥ 0.5 mm` 判据均未动。
- 未动 `TOP_EDGE_PANEL_PLAN.md:87`（首轮 0.800 带「(旧值已废止)」标记）与 `:112`
  （0.525/0.600 废止说明）：这两处是有意的历史留痕，不是未同步的旧值。

---

## 2026-10-20 - #14 - 锯线偏移由 0.2 mm 增至 0.5 mm，成品高 38.5 mm（正好等于硬上限）；两处距离误判更正

### 决策

- **锯线偏移 0.2 → 0.5 mm（2026-10-20，项目负责人）**：「你把成品板从 38.2 改为
  38.5，问题 2 不就不紧了嘛」。执行方式与 #13 相同——**不改设计、不移动任何元件、
  不放宽 `≥ 0.5 mm` 锯线净距判据，只把锯线本身从 KiCad `Y=−0.2` 再向下挪 0.3 mm 到
  `Y=−0.5`**。成品板高 `38.2 → 38.5 mm`，正好**等于** `DESIGN.md §2` 硬上限、未超出。
  拼板外框 `99.3 × 70.0 mm`、工艺边 `W ≥ 32 mm` 均未改动；锯线不额外加宽工艺边，
  而是吃掉工艺边内侧 0.5 mm，锯线以下可抛弃牺牲条为 `31.5 mm`。该许可仍**仅限
  顶部工艺边方案**；单板/V-cut/邮票孔等其它拆分方式成品高仍为 `38.0 mm`。
- **两处距离误判更正（2026-10-20，本次复核发现）**：
  1. **0805 焊盘误判**：C1#1 / C2#1 实际为 90° 旋转，近边在 `Y=0.550` 而非 0.325。
     F.Cu 最近铜是过孔环 @(29.500, 0.700)，r=0.300，近边 `Y=0.400`。该过孔在 Gerber
     中按圆弧（G02/G03）出图，坐标正则只取到圆心，直接量 Gerber 会误读为 0.700。
     层集为 F.Cu + In1_Cu + In2_Cu + B.Cu。
  2. **内层"锯线够不到"误判**：拼板锯切贯穿全部铜层。In1/In2 GND 铺铜**轮廓**故意
     比板框外扩 0.5 mm 画出（KiCad 常规做法），量轮廓得无意义的 0.000；必须量
     FILL。In1/In2 GND FILL 底边 `Y=0.2005`，与 manifest 的 `copper_ymax_mm` 逐位一致。
- **关键后果——#13 的结论在内层不成立**：在旧锯线 `Y=−0.2` 下，In1/In2 实际净距仅
  **0.4005 mm，低于 0.5 mm 判据**。#13 记载的「F.Cu 0.525 mm、余量仅 0.025 mm，判据
  满足」在最紧的内层上并不成立（真实最紧处是 0.4005 mm 的内层，而非 0.525 mm 的
  F.Cu）。故 0.5 mm 的偏移量是为消除这处**真实的不足 0.5 mm** 而设，不是单纯多留板高。

### 变更

- `tools/generate_panel.py`：`SAW_Y = -0.5`，`FIN = 38.5`（`FIN = H + abs(SAW_Y)`，
  `FIN_HARD_LIMIT = 38.5` 不变）；`H <= FIN <= FIN_HARD_LIMIT` 护栏原本即允许恰好
  38.5，未改动；第 1 条 F.Fab 标注改 `PROCESS EDGE 31.5mm NO COPPER`，第 3 条改
  `"SAW Y=-0.5: GAP 0.9mm F/B (via ring) / 0.7mm In1-2 (GND fill) OK >=0.5mm"`；
  MANIFEST 生成器改写为输出**按层距离阶梯**（F/B 0.9000 mm、In1/In2 0.7005 mm，
  锣边 ±0.2 mm 后 In1/In2 净 0.5005 mm）与上述两处更正，数值由计算得出而非字面量；
  模块注释修正三处已过期的 `board.GetVias()` 表述（该 pcbnew 中不存在此 API，过孔以
  `PCB_VIA` 形式出现在 `board.GetTracks()` 内，取其 extents 须用
  `GetBoundingBox()`）。
- `docs/design/DESIGN.md §2`：特别许可偏移量 `0.2 → 0.5 mm`、成品高 `38.2 → 38.5 mm`；
  上限表述由「38.5 mm，不得超过」改为「成品板高硬上限为 `38.5 mm`（等于即上限，不得
  超出）」，以消除「恰好等于上限」与「不得超过」的表面矛盾。
- `docs/production/TOP_EDGE_PANEL_PLAN.md`：§1 末条（成品 38.5 mm、正好等于硬上限）
  并新增**工艺边宽度与锯线偏移取舍**条目（38 + 32 = 70 不变，锯线以下牺牲条 31.5 mm，
  并注明 MANIFEST 的 `32.0 mm` 量的是 `y=38→70` 整段工艺边、两个测量区间不冲突）；
  §3.1（锯线位置）、§3.2.1（重写为两轮更正 + 按层阶梯表 + 旧值废止及后果）、§4 第
  1/2 项、§7 两处距离标注表述同步。**门禁字面量全部保留**：`路线 A 保持 BLOCKED`、
  `路线 B`、`V-cut`、`38.5 mm`。V-cut 路线维持 BLOCKED。
- `fabrication/panel_top_edge/`（gitignored，未提交）：拼板重出，Edge.Cuts 仍为
  99.3 × 70.0 mm 净矩形（`Y0 = -32` 未改动）。

### 验证

- **生成脚本重放**：`python3 tools/generate_panel.py` 全绿——锯线 `Y=-0.5 mm →
  成品 38.5 mm`（设计 38.0、硬上限 38.5、仅工艺边方案）；主板 Edge.Cuts 32 形
  （27 直线 5 弧）重放；工艺边无铜检查 OK（27 封装、749 走线含 95 过孔全部 Y≥0，
  铜层未被移动）；pro PINNED；F.Fab refs=4（预期 4）、F.Fab 增量 36（预期 36）；
  reload 检查 Edge.Cuts=4、封装 27；三条标注框均在 0–99.3 mm 板框内。
- **铜层阶梯独立复算**：按层最近铜 F.Cu/B.Cu 近边 0.4000、In1/In2 FILL 底边 0.2005，
  KiCad 与 Gerber 交叉核对，内层逐位一致（−0.2005）；距 `Y=−0.5` 锯线分别为
  0.9000 / 0.7005 mm。
- **打包门禁**：`python3 tools/package_gerber_preview.py --panel` PASS，`AUDITS`
  18 项全跑（`audits_ran: 18`）；`drc_gate` 记录 `exit_code 5 / violations 4 /
  unconnected 0 / footprint errors 0 / zones_refilled false`，与 #13 基线一致，全程
  无 `--refill-zones` / `--save-board`，未重新铺铜；BOM/CPL 快照 8 项漂移引用新鲜。
- **DRC 快照时效性核对**：打包产出的 `checks/drc.rpt`（2026-10-20 13:48）哈希与
  MANIFEST `checks.drc.rpt` 条目逐位一致，与拼板目录 `panel-drc.rpt` 正文仅时间戳
  一行不同——4 条 violation 基线确为本次重出后的当前状态，非旧快照。
- **主 PCB 未被触碰**：`git status --porcelain -- PCIe_to_M2.kicad_pcb` 为空。

### 仍未完成、不得混淆为已完成

- §4 五项 0/5；第 1、3、4、5 项与第 2 项在线预览半边必须在线完成；拼板 fiducial
  开放项随第 4 项裁决。路线 A 仍 BLOCKED（推荐线路状态见 `PRODUCTION.md §6`）。
  本条替换 #13 中的成品高度与距离阶梯结论；#13 保留为历史记录。

---

## 2026-10-20 - #13 - 工艺边方案特别许可：锯线偏移 0.2 mm，成品高 38.2 mm（≤ 38.5 mm 硬上限）；0.800 mm 距离值更正；拼板 DRC 基线 31 条之谜解决

### 决策

- **锯线位置与成品高度（2026-10-20，项目负责人）**：「记录文档，允许锯线完成后成品从
  38.0 变成最大 38.5，来执行吧」+「这是工艺边方案下的特别许可」。执行方式经确认：
  **不改设计、不移动任何元件、不放宽 `≥ 0.5 mm` 锯线净距判据，只把锯线本身从
  `y=38`（KiCad `Y=0` 板边）向下挪 `0.2 mm` 到空工艺边内（KiCad `Y=−0.2`）**。
  成品板高 `38.0 → 38.2 mm`，在 `DESIGN.md §2` 硬上限 `38.5 mm` 内（余量 0.3 mm）。
  拼板外框 `99.3 × 70.0 mm`、工艺边宽 `32 mm` 均不变。该许可**仅限顶部工艺边方案**，
  已按此口径写入 `DESIGN.md §2` 与 `TOP_EDGE_PANEL_PLAN.md`；单板/V-cut/邮票孔等其它
  拆分方式成品高仍为 `38.0 mm`。
- **距离值更正**：文档记载的「最近铜 0.800 mm、余量 0.300 mm」是**量到 `y=38` 板边**
  的值，对锯线（`Y=−0.2`）不成立。锯线处真实最近铜是 0805 焊盘 C1#1/C2#1 的近边
  （Y=0.325）：**F.Cu 0.525 mm（余量仅 0.025 mm，最紧处）**、B.Cu 0.600 mm
  （过孔 @(29.5, 0.7)，近边 Y=0.400）、In1/In2 0.7005 mm（内层，锯线够不到）。
  两个外层值均 ≥ 0.5 mm，判据仍满足。已按 AGENTS §4.3 在
  `TOP_EDGE_PANEL_PLAN.md §3.2.1` 记录更正依据，图纸 F.Fab 第 3 条标注改为
  `"SAW Y=0.2: NEAREST COPPER 0.525mm F.Cu pads / 0.600mm B.Cu  (>=0.5mm OK)"`。
- **拼板 DRC 基线 31 条之谜（2026-10-20 定位）**：拼板 DRC 一度报 31 条（真实 4 +
  27 条 `[lib_footprint_issues]`）。根因：拼板目录缺 `fp-lib-table`，kicad-cli 的
  `${KIPRJMOD}` 解析到 `fabrication/panel_top_edge/` 而非仓库根，`Custom`/`Production`
  两个 pretty 库全部解析失败。控制实验：主板放进同样新目录、库解析失败后同样报
  31；补上指回仓库根 `libraries/` 的重定向表后立即回到 4/4/0/0。拼板铜层为主板的
  逐字节复制，电学规则不可能产生差异——是解析问题，不是设计问题。

### 变更

- `tools/generate_panel.py`：锯线常量 `SAW_Y = -0.2`，`FIN = 38.2`，
  `FIN_HARD_LIMIT = 38.5`；新增 Step-0 fail-closed 前置护栏；独立 F.Fab 锯线段
  （KiCad `Y=-0.2`、宽 0.2 mm）与第 3 条 F.Fab 距离标注（新数值）；**每轮运行
  重写拼板目录的 `fp-lib-table`**（URI 为 `${KIPRJMOD}/../../libraries/*.pretty`），
  与既有 `panel.kicad_pro` 钉死一同保证拼板 DRC 基线可从干净检出重放；MANIFEST
  生成器新增 `fp-lib-table` 工件条目与「31 条假象」成因说明（含控制实验）。
- `docs/design/DESIGN.md §2`：板框 38.0 mm 行之后新增**工艺边方案特别许可**条目
  （38.2 mm、仅限该方案、非一般性放宽、后续偏移须重新申请）。
- `docs/production/TOP_EDGE_PANEL_PLAN.md`：§1 末条（成品 38.2 mm + 许可口径 +
  硬上限 38.5 mm）、§3.1（锯线位置表述）、§3.2.1（2026-10-20 更正阶梯
  0.525/0.600/0.7005，保留 2026-10-19 首轮 0.800 记录作历史）、§4 第 1/2 项
  （成品 `99.3 × 38.2 mm`、标注新数值）、§7（DRC 基线双输入条目 + 完成度表述
  更新）。**门禁字面量全部保留**：`路线 A 保持 BLOCKED`、`路线 B`、`V-cut`、
  `38.5 mm`；新增 `38.2 mm`。V-cut 路线维持 BLOCKED（dome 0.6–1.0 mm 宽于锯缝，
  需按 dome 宽度重测后才能启用）。
- `fabrication/panel_top_edge/`（gitignored，未提交）：`fp-lib-table` 由生成脚本写入；
  拼板重出后 `panel-drc.rpt` 回到 4 条 warning / 0 未连接 / 0 封装错误。

### 验证

- **生成脚本重放**：`python3 tools/generate_panel.py` 全绿——锯线 `Y=-0.2 mm →
  成品 38.2 mm`；主板 Edge.Cuts 32 形（27 直线 5 弧）重放；工艺边无铜检查
  OK（27 封装、749 走线含 95 过孔全部 Y≥0）；pro PINNED；F.Fab 增量 36
  （32 轮廓 + 1 锯线 + 3 标注）；reload 检查 Edge.Cuts=4、封装 27；三条
  标注框均在 0–99.3 mm 板框内。
- **拼板 DRC 基线复现（不重铺铜）**：拼板目录就地
  `kicad-cli pcb drc --exit-code-violations --severity-all panel.kicad_pcb`
  → 退出码 5、4 条 violation（2× `[missing_courtyard]` + 2×
  `[npth_inside_courtyard]`，H6/H7，均 `Local override; warning`），
  与主板文档化基线一致。全程无 `--refill-zones` / `--save-board`。
- **打包门禁**：`python3 tools/package_gerber_preview.py --panel` PASS，
  `drc_gate` 记录 `exit_code 5 / violations 4 / warnings 4 / unconnected 0 /
  footprint errors 0 / zones_refilled false`；`AUDITS` 18 项全 PASS；BOM/CPL
  快照 8 项漂移引用新鲜。
- **主 PCB 未被触碰**：`git status --porcelain -- PCIe_to_M2.kicad_pcb` 为空。

### 仍未完成、不得混淆为已完成

- §4 五项 0/5；第 1、3、4、5 项与第 2 项在线预览半边必须在线完成；拼板
  fiducial 开放项随第 4 项裁决。路线 A 仍 BLOCKED（推荐线路状态见
  `PRODUCTION.md §6`）。`tools/package_gerber_preview.py` 的 `--panel`
  能力为本次一并验证、待提交的改动，与本条目同批入版本控制。

---

## 2026-10-19 - #12 - 路线优先级切换：路线 A 为推荐线路、路线 B 降为备份线路；可重复生成产物不入库

### 决策

- **路线优先级切换（2026-10-19）**：项目负责人决定采用顶部工艺边方案后，
  **嘉立创生产（路线 A）取代手工路线成为推荐线路**，**手工路线（路线 B）为备份线路**。
  该切换只改变推荐/回退优先级，**不改变放行状态**：`TOP_EDGE_PANEL_PLAN.md §4` 五项 PASS
  完成度仍为 0/5（第 2 项图纸半边完成），路线 A 下单前仍保持 BLOCKED；备份线路随时可下单。
- **可重复生成的产物不提交**：项目负责人明确「可以重复生成的产物不提交」。因此
  **不建立 `docs/production/gerber_previews/` 归档副本**（该目录在本次工作中已删除，
  删除前确认从未纳入版本控制）；拼板产物、导出包、制造包一律留在 gitignored 的
  `fabrication/` 与 `outputs/`，可追溯性由入库的生成/打包脚本承担。

### 变更

- `PRODUCTION.md §6`：新增 2026-10-19 推荐/备份状态表；路线 A 节首条改为
  「推荐线路（2026-10-19 起），但放行前保持 BLOCKED」；路线 B 节由「当前选择」改为
  「状态：备份线路」。§7 由「路线 B 已选定」改为推荐/备份并列，最终行动清单第 1、3、5 项
  改为两条路线并列执行口径。§1.1 历史行中两处「已选路线 B」改为「备份路线 B（2026-09-08 选定）」。
  **门禁字面量全部保留**：`路线 A 保持 BLOCKED`、`路线 B`、`V-cut`、`结构性判定仍为 FAIL`、
  成品高度硬上限、`38.5 mm`、`38.2 mm`、`V-cut +/-0.4 mm` 38.4 mm。
- `OPEN_ITEMS.md`：「首板装配路线」行改为推荐/备份双行状态，行动清单项 7 同步；
  `JLC BOM/CPL（仅路线 A）`、`首板下单阻塞项`、`首板后量产放行关卡`、`禁止降级成` 保留。
- `TOP_EDGE_PANEL_PLAN.md`：首段记录路线切换；§4 第 2 项证据列、§4 归档物、§6 文档同步清单、
  §7 现状条目改为「脚本已入库 + 产物 gitignored 可重放」口径，删除「由项目负责人决定，
  本阶段未擅动」的搁置表述。§6 中指向 `ASSEMBLY_ROUTES.md` 的同步项标注为**该文件不存在于
  本仓库**（2026-09-08 闭环记录实际在 `OPEN_ITEMS.md`），不新建文件。
- `JLC_ORDER_CHECKLIST.md §1`：补注该节为 2026-09-08 历史记录，路线 A 获批后需按
  `TOP_EDGE_PANEL_PLAN.md §5` 重新填写；§2 表格原值保持不变。
- `CHANGELOG.md #11`：「生成脚本亦未入库」「归档缺口由项目负责人决定」两处过时表述改为
  指向本条目。

### 验证

- **导出包能力**：`tools/package_lceda_import.py` 重跑通过——`export-ready: PASS`
  （22 个原理图元件 / 27 个 PCB 封装匹配，5 个纯机械 PCB-only：H3–H7），产出
  `outputs/lceda/PCIe_to_M2_KiCad_Project_2026-10-19_4fcafa5.zip`
  （57 文件，166951 字节，gitignored，未提交）。
- **DFM 检查与制造包能力**：`tools/package_gerber_preview.py` 重跑通过，产出
  `fabrication/jlcdfm_preview_2026-10-19/`（GERBER_DRILL_PREVIEW 67744 字节、
  JLC_DFM_UPLOAD 63708 字节，gitignored，未提交）。18 道 `AUDITS` 全 PASS，
  BOM/CPL 快照 8 项漂移引用新鲜。
- **DRC 门禁基线复现（fail-closed）**：manifest `drc_gate` 记录
  `exit_code 5`、`violations 4`、`warnings 4`、`unconnected 0`、`footprint errors 0`，
  与 `PRODUCTION.md §1.1` 登记的 H6/H7 courtyard 4 条 warning 基线逐项一致；
  该命令非零退出属预期行为，门禁状态由 18/18 `AUDITS` 单独确立。
- **主 PCB 未被触碰**：`git status --porcelain -- PCIe_to_M2.kicad_pcb` 为空；
  两条打包路径均在副本或临时工作副本上操作。
- **18 道门禁全部 PASS**（`tools/generate_manufacturing_preview.py` 的 18 项 `AUDITS`
  直接执行：18 PASS / 0 FAIL；整条 release pipeline 仍在自身 DRC 关卡按基线非零退出，
  属预期行为，非回归）。
- **仍未完成、不得混淆为已完成**：§4 五项 0/5，第 1、3、4、5 项与第 2 项在线预览半边
  必须在线完成；拼板 fiducial 开放项随第 4 项裁决；`3313` Gerber 的新在线 CAM/DFM 任务号
  仍未取得，`PREVIEW_ONLY_NOT_RELEASED` 保持不变。

---

## 2026-10-19 - #11 - 路线 A 重开候选建立：顶部（金手指对侧）单边 ≥32 mm 无铜工艺边方案

### 决策

- **重开路线 A 的候选建立（非解锁）**：负责人 2026-10-19 决定重开嘉立创 SMT 路线 A，
  首选候选为**「仅在金手指对侧（俯视 y=38 侧）加工艺边、宽度 ≥32 mm、不铺铜、可掰掉或切掉」**；
  路线 B（只制 PCB 后人工装配，2026-09-08 参数）全程保留为回退。拼板 `99.3 × 70.0 mm`
  恰好补足嘉立创 SMT 机器 70×70 mm 下限。
- **候选建立不改既有状态**：本条目只记录候选建立（方案文档 + 拼板图 + 距离实测），
  路线 A 在 §4 五项 PASS 条件全部满足且拼板图/生产稿归档前**保持 BLOCKED**；
  解锁时另立条目（`TOP_EDGE_PANEL_PLAN.md §6`）。
- **无铜工艺边是默认约束**（不镀金、不盖绿油、无占位焊盘，AGENTS §1.3/§1.5）；
  其唯一可能例外是拼板基准 mark（fiducial）——属开放项，在第 2/4 项在线预览裁决，
  两种裁决（工艺边放极少数 intentional 铜 pad / 移到成品板边）均不影响 BOM（fiducial 非器件）。

### 变更

- `docs/production/TOP_EDGE_PANEL_PLAN.md`：新增（commit `58d4af3` 建立方案正文；
  本批次补 §3.2.1 距离实测、§4 第 2 项证据列、§7 现状澄清）。纯文档条目，不改主
  PCB/Gerber/BOM；18 道 `AUDITS` 不受影响。
- `fabrication/panel_top_edge/`（**gitignored，未入库**）：`panel.kicad_pcb`（99.3 × 70.0 mm，
  主板内容逐字节复制 + 32 mm 顶部工艺边，工艺边无铜无件）、`gerber/`（Edge.Cuts/Gerger/drill
  预览）、`MANIFEST.txt`；生成脚本已按 #12 决定入库为 `tools/generate_panel.py`
  （提交 `4fcafa5`），产物保持 gitignored 并可一键重放再生。
- `TOP_EDGE_PANEL_PLAN.md §3.2.1`：分离线（俯视 y=38 = KiCad Y=0）最近铜距离实测
  **0.800 mm**（最近对象 `PCB_TRACK`，≥0.5 mm，余量 0.300 mm）；阶梯 0.800/0.900 mm（走线）、
  1.000 mm（过孔）、1.350/1.500 mm（走线）、1.550 mm（焊盘 C2/C1）；H4 焊盘场底 6.025 mm、
  H5 底 18.025 mm、J2 最近焊盘底 2.775 mm。该值以第 3 条 F.Fab 标注印在拼板图工艺边条内。

### 验证

- **测量独立路径（AGENTS §2.1/§2.2）**：0.800 mm 在**未修改过的、独立加载的主板文件**上测量
  （拼板内容为主板逐字节复制、从未平移，故对拼板同样权威）；不依赖拼板自身构造假设。
- 拼板本地核对：`panel-Edge_Cuts.gm1` 为 99.3 × 70.0 mm 净矩形；三条 F.Fab 标注全部落在
  0–99.3 mm 板框内；**工艺边无铜**由未修改主板的独立加载证明（规避「板变更后再读
  `GetFootprints()/GetTracks()` 段错误」陷阱，no-copper 检查在独立进程执行）。
- 主 PCB 18 道 `AUDITS` 仍 **18 PASS / 0 FAIL**：拼板为独立 `.kicad_pcb`，主板的
  99.3 × 38 mm 边界锁不动。
- **本条目未验证、不得混淆为已完成**：§4 五项完成度 **0/5**（第 2 项**半完成**——
  图纸距离标注 0.800 mm 已出，「预览确认不接触 J1 插入边」半边仍待订单页；第 1、3、4、5 项
  须在线完成）；路线 A 仍 BLOCKED。
- **范围限定**：拼板按 §3.1 用工艺孔 + 锯切分离，0.800 mm 是对**锯线**的裕量证明；
  §3.2 的 V-cut 路线（dome 0.6–1.0 mm）仍属备选未启用，若改走 V-cut 须将 0.800 mm 与
  dome 宽度叠加重算后方可启用。
- **归档口径（按 2026-10-19 负责人指示修订，取代本条目初稿的「由项目负责人决定是否入库」表述）**：
  「可重复生成的产物不提交」——拼板产物保持 gitignored，不成立
  `docs/production/gerber_previews/` 之类归档副本；可追溯性由入库的生成脚本承担
  （已入库为 `tools/generate_panel.py`，提交 `4fcafa5`，详见 #12）。

---

## 2026-10-17 - #10 - 新增 Gerber 打包工具 `tools/package_gerber_preview.py`（固化 2026-10-16 的一次性打包流程）

### 决策

- **固化而非复制**：2026-10-16 的打包（`fabrication/jlcdfm_preview_2026-10-16/`）由一次性驱动脚本完成。由于 §1.1 登记的 4 条 H6/H7 warning 基线使发布流水线 `generate_manufacturing_preview.py` 的 DRC 门（`run()` 语义，任何非零即中止）按设计停摆，流水线**到达不了**导出步，因此需要一条一等公民的打包路径：新工具逐步复刻流水线，唯一偏差是 DRC 命令原样执行（含 `--exit-code-violations --severity-all`）但**容错其非零退出**，并在 MANIFEST 的 `drc_gate` 块如实记录（命令、退出码 5、4 violations / 4 warning 条目 / 0 unconnected / 0 footprint errors，以及理由）。
- **fail-closed 基线锁（§6.3）**：容错不等于放行。DRC 报告必须复现 §1.1 文档基线（4 warnings、0 errors、0 unconnected、0 footprint errors）才继续打包；任何偏离（含报告格式本身不可解析）中止，不产出包。
- **不新增门禁**：`package_gerber_preview.py` 是交付工具而非门禁，未注册进 `AUDITS`（保持 18 道不变，§6.4）；但登记进 `VERIFICATION_TOOLS`（静态清单），使 MANIFEST 记录其 sha256，保持可追溯。
- **消除 MANIFEST 列表漂移源**：`first_board_order_blockers`（4 项）与 `production_release_gates_after_first_board`（2 项）原为 `main()` 局部变量，复制进第二份 MANIFEST 构建器会漂移（本仓库 2026-09-30 fff14f2 教训同构）；已提升为模块级常量 `FIRST_BOARD_ORDER_BLOCKERS` / `PRODUCTION_RELEASE_GATES_AFTER_FIRST_BOARD`，两个 MANIFEST 构建器共用同一来源，内容逐字不变。

### 变更

- `tools/package_gerber_preview.py`：新增。`--date`（ISO 8601，§5.5，默认当日）参数；复用流水线的 `KICAD_CLI` / 路径常量 / `run` / `sha256` / `normalize_generated_timestamps` / `write_deterministic_zip` / `check_bom_cpl_drift`；产出与流水线同构的 `fabrication/jlcdfm_preview_<日期>/`（package/ 15 文件、checks/ 22 文件、双 ZIP、MANIFEST.json 含 `drc_gate` 与 `audits_ran` 字段）。
- `tools/generate_manufacturing_preview.py`：`VERIFICATION_TOOLS` 追加 `"tools/package_gerber_preview.py"`；两个 MANIFEST 列表提升为模块级常量，`main()` 改用常量。无门禁阈值或判定逻辑改动。
- `docs/production/BOARD_DATA.md`：用途行改为指向 `package_gerber_preview.py --date <生成日>`；「Gerber 生成」行同步。
- `docs/production/PRODUCTION.md`：99.3 mm 本地预览生成说明改为 `python3 tools/package_gerber_preview.py --date YYYY-MM-DD` 并注明唯一偏差与 fail-closed 基线；「下单前重新生成」注记同步。
- `docs/CHANGELOG.md`：本条目。

### 验证

- `python3 tools/package_gerber_preview.py --date 2026-10-17` 端到端 **PASS**：`fabrication/jlcdfm_preview_2026-10-17/` 生成，`PCIe_to_M2_GERBER_DRILL_PREVIEW_2026-10-17.zip`（67,742 字节，sha256 `aae5c34542588a561ee2ecbd9860c59937bd3011cddf88cff6d1a4ab1d1a162f`）、`PCIe_to_M2_JLC_DFM_UPLOAD_2026-10-17.zip`（63,706 字节，sha256 `7485d9c73964f37acec809130e9626459cf4a6fe17a14505b4e503f448f3773d`）；MANIFEST `drc_gate` 记录退出码 5、基线 4/4/0/0 复核通过，`audits_ran = 18`。
- 与 2026-10-16 一次性包的 MANIFEST 对照：`first_board_order_blockers`（4 项）与 `production_release_gates_after_first_board`（2 项）**逐字一致**，确认常量化重构无内容漂移。
- 发布流水线行为不变：`python3 tools/generate_manufacturing_preview.py --date 2026-10-17` 仍按 §1.1 设计在 DRC 门中止（`Release check failed`，无 allowlist 的既有语义），BOM/CPL 前置刷新正常。
- 18 道 `AUDITS` 按流水线同款跑法（`python3 tools/<脚本>`）逐条独立执行：**18 PASS / 0 FAIL**（输出留存 `/tmp/audit18c/`）。PASS 措辞按 §5.1 复核：仅 `audit_documented_bom.py` 披露跳过（66 executed / 22 skipped，`JLC_CN_EVIDENCE.md` 缺失），其余 17 道无条件 PASS。

---

## 2026-10-16 - #9 - 装配图生成脚本注册为第 18 道门禁

### 决策

- **撤销 #8 的「不新增门禁」**：`tools/generate_hand_assembly_drawings.py` 注册进 `AUDITS`，门禁计数 17→18 道。理由——`docs/assets/assembly/*.svg` 与 `HAND_ASSEMBLY_MANUAL.md` 是 Route B 首板的直接交付物，此前只有 #8 的**恢复提交**保证它们一次对齐，此后任何一方漂移都不会有门禁兜底；#8 修复的正是这类漂移（料号过期 + SVG 陈旧 14 个 PCB 提交），把它固化为常设门禁比保留一次性修复更稳。
- **新增门禁而非改阈值**：本次是新增一道门禁，未触碰任何既有门禁的阈值或判定逻辑，符合 §6.4 不可变性；注册位置追加在元组末尾，不重排既有 17 道。
- **门禁语义为「重生成 + 交叉核对」**：脚本会先按当前 `PCIe_to_M2.kicad_pcb` 重写 3 张 SVG，再逐一比对 `HAND_ASSEMBLY_MANUAL.md` 中 21 个位号的 LCSC 编号。写操作全部在读手册之前执行，且流程 fail-closed，因此脚本异常退出时 SVG 仍是本次 PCB 的最新重生成结果，不会出现"校验失败但旧图残留"。

### 变更

- `tools/generate_manufacturing_preview.py`：`AUDITS` 元组追加 `"generate_hand_assembly_drawings.py"`（17→18 项，元组实际行区间 29–51；含 3 行注释说明该门禁用途）。
- `docs/production/BOARD_DATA.md`：门禁计数 17 道→18 道、17/17→18/18，并补注第 18 道门禁职责。
- `docs/production/PRODUCTION.md`：17 个脚本→18 个脚本、行区间 29–47→29–51、17/17→18/18。
- `docs/CHANGELOG.md`：#8 决策行标注已由 #9 撤销；本条目。

### 验证

- 18 道 `AUDITS` 逐条独立执行：**18 PASS / 0 FAIL**。逐条输出留存于 `/tmp/audit18/`。
- PASS 措辞按 §5.1 复核：仅 `audit_documented_bom.py` 披露跳过（66 executed / 22 skipped，原因为 `docs/production/JLC_CN_EVIDENCE.md` 缺失），其余 17 道均为无条件 PASS。

---

## 2026-10-16 - #8 - 恢复人工焊接手册并修复装配图生成脚本（料号过期 + SVG 陈旧）

### 决策

- **手册按原路径恢复**：`docs/production/HAND_ASSEMBLY_MANUAL.md` 在 `04e275a`（2026-09-30 清除 archive/ + reference/）被删除，`tools/generate_hand_assembly_drawings.py` 硬编码该路径，脚本因此必然崩溃。从 `04e275a^` 恢复原文，而非改写脚本路径，以保持生成工具与文档树结构一致。
- **`POWER_VALIDATION.md` 不做恢复，做重定向**：归档原件含 4 个内部死链且 L1 描述已过期；改为指向 `../tracking/OPEN_ITEMS.md` 的电源验证条目与 `../design/DESIGN.md §6`。
- **不新增门禁（已于 #9 撤销）**：本节初稿决定不注册进 `AUDITS`、门禁计数维持 17 道；随后按要求改为注册为第 18 道，见 `#9`。

### 变更

- `docs/production/HAND_ASSEMBLY_MANUAL.md`：恢复（21 个位号装配表、DNP/`CP` 禁止规则、焊接能力、检查与首次上电流程、签核表）；L1 行修正为 `C3002649`（CKST0605-6.8uH/M，5.0 A 额定 / 7.0 A 饱和）；电源验证引用重定向；§8 补充"脚本会逐一比对 LCSC 编号，换料必须同时改文档与脚本"。
- `tools/generate_hand_assembly_drawings.py`：`EXPECTED_CNUMS["L1"]` 过期料号 `C3002635` → `C3002649`。此前即使手册恢复正确，脚本仍会以 `Assembly manual BOM mismatch` 失败。
- `docs/assets/assembly/*.svg`（3 个文件）：**重新生成，非格式改动**。已提交版本来自 `4d1cb21`（2026-09-14），而 `PCIe_to_M2.kicad_pcb` 此后又推进 14 个提交至 `5d153d8`（2026-09-30），故三张图内容陈旧——每个文件新增 15 个圆形几何元素（焊盘相关），源自其间封装庭院同步、L1 F.Fab 轮廓变更等 PCB 提交。21 个编号标记（POWER 1–16、CONNECTOR 17–21）位置已逐一核对。
- `docs/README.md`：活跃文档 13→14 个、`production/` 5→6 个文件、索引行与目录树登记手册。
- `docs/CHANGELOG.md`：本条目

---

## 2026-10-15 - #7 - announce 修改管控约束：两次人工确认 + 基线一致性门禁

### 决策

- **新增约束**：announce/ 内任何声明的内容修改，必须经过两次独立人工确认后方可合入；未获两次人工确认的修改一律不得进入本包。
- **机器侧执行**：两次人工确认属提交评审环节责任，门禁无法替代；门禁的作用是迫使任何声明内容修改显式同步基线，使变更留下可追溯痕迹。

### 变更

- `announce/README.md`：新增修改管控条目
- `AGENTS.md`：§6.7 落地通用原则（声明类内容修改管控）
- `tools/audit_announce_modification.py`：fail-closed 基线一致性门禁，纯 stdlib
- `tools/announce_baseline.json`：6 份声明文件的 SHA-256 基线（version 1）
- `tools/generate_manufacturing_preview.py`：AUDITS 元组注册新门禁，16→17 项
- `docs/production/PRODUCTION.md`：门禁计数 16→17、行区间 29–46→29–47
- `docs/production/BOARD_DATA.md`：门禁计数 16 道→17 道、16/16→17/17
- `docs/CHANGELOG.md`：本条目

---

## 2026-09-30 - #6 - L1 换型 CKST0605-6.8uH/M，闭合 R10 审计限流余量阻断项

### 决策

- **L1 换型：CKST0603-3.3uH/M → CKST0605-6.8uH/M**：解决 R10 审计发现的 ILpeak 4.07A > min CL 3.8A 问题。
- **零铜改动**：CKST0605 与 CKST0603 焊盘几何完全相同（原厂规格书确认），铜纹、锡膏、阻焊层零改动。
- **唯一改动**：F.Fab 丝印轮廓 7.4→7.5mm（非生产层）。

### 变更

- `PCIe_to_M2.kicad_sch`：L1 值 3.3uH → 6.8uH，封装 CKST0603 → CKST0605，料号 C3002635 → C3002649
- `PCIe_to_M2.kicad_pcb`：同上 + F.Fab 轮廓 7.4→7.5mm
- `bom/jlc_preview_current/PCIe_to_M2_current_jlc_bom_preview.csv`：L1 条目更新
- `bom/jlc_preview_current/PCIe_to_M2_current_front_cpl_raw.csv`：L1 条目更新
- `docs/production/BOM.md`：更新 L1 规格、选型依据、风险记录
- `docs/design/DESIGN.md`：更新 §6.5 选型依据、代价分析、首板测试项、换型记录
- `docs/production/PRODUCTION.md`：BOM 表格 L1 行
- `docs/production/JLC_ORDER_CHECKLIST.md`：MLCC 纹波风险说明、L1 换型历史
- `docs/REFERENCE_CONNECTOR.md`：footprint 引用（3 处）
- `README.md`：L1 规格表、封装引用
- `docs/AUDIT_HISTORY.md`：R10 审计状态更新、r_c 假设说明
- `docs/tracking/OPEN_ITEMS.md`：新增 J2 分流条目、L1 更新、R10 处理记录
- `docs/CHANGELOG.md`：本条目

### 关键数据

| 参数 | CKST0603-3.3uH | CKST0605-6.8uH |
|---|---|---|
| 感量 | 3.3 µH | **6.8 µH** |
| Isat | 9.5 A | **7.0 A** |
| Irms | 6.0 A | 5.0 A |
| DCR max | 26 mΩ | 44 mΩ |
| 余量 vs max CL (6.4A) | +48% | **+9.4%** |
| ILpeak @ 3A | 4.07 A (> min CL 3.8A ❌) | **3.52 A (< 3.8A ✓)** |
| 纹波电流 | 2.13 A | **1.04 A** |
| PCB 铜改动 | 无 | **无** |

### 审计驱动

- **R9 审计（2026-09-28）**：发现 Isat 5.0A < max CL 6.4A（-22%）→ 换 3.3µH（Isat 9.5A）
- **R10 审计（2026-09-30）**：发现 ILpeak 4.07A > min CL 3.8A → 换 6.8µH（ILpeak 3.52A）
- **CKST0605-6.8uH/M (C3002649)**：Isat 7.0A（+9.4%），LCSC 断货（淘宝可购），$0.12-0.06

### 提交

- `5d153d8` L1 换型 CKST0605-6.8uH/M，闭合 R10 审计限流余量阻断项

---

## 2026-09-29 - #5 - 删除 archive/ 和 reference/，OPEN_ITEMS.md 精简，引用指向实际内容

### 决策

- **删除 archive/ 和 reference/ 目录**：目的是减少无效文件，而非简单还原。已归档证据通过 git 历史追溯。
- **OPEN_ITEMS.md 精简**：542 行 → 124 行，移除所有已完成/已关闭项，仅保留未决事项和待拍板项。
- **引用指向实际内容**：不再引用已删除文件，改为指向合并后的文档章节（AUDIT_HISTORY.md、REFERENCE_CONNECTOR.md、REFERENCE_SCHEMATIC.md）。

### 变更

- 删除 `docs/archive/`（123 个文件）和 `docs/reference/`（159 个文件）
- `OPEN_ITEMS.md`：542 行 → 124 行，移除已完成/已关闭项
- `DESIGN.md`：更新 3 处引用，指向合并后的文档
- `PRODUCTION.md`：替换「归档引用」章节为「详细参考」，指向活跃文档
- `AUDIT_HISTORY.md`：移除对已删除目录的引用
- `REFERENCE_CONNECTOR.md`：更新取证脚本引用，标注已归档
- `REFERENCE_SCHEMATIC.md`：更新取证脚本引用，指向 REFERENCE_CONNECTOR.md
- `README.md`：移除 archive/ 和 reference/ 目录，更新维护规则
- `CHANGELOG.md`：本条目

### 关键数据

- **删除文件数**：282 个（archive/ 123 + reference/ 159）
- **OPEN_ITEMS.md**：542 行 → 124 行（-77%）
- **活跃文档**：11 个（不变）
- **目录数**：3 个活跃目录 + assets/（不变）
- **引用修复**：DESIGN.md 3 处、PRODUCTION.md 1 处、AUDIT_HISTORY.md 1 处、REFERENCE_CONNECTOR.md 15+ 处、REFERENCE_SCHEMATIC.md 4 处、README.md 全部更新

### 提交

- `04e275a` 删除 archive/ 和 reference/，精简 OPEN_ITEMS.md，修复引用

---

## 2026-09-29 - #4 - 恢复被删除文件，拒绝虚构引用

### 决策

- **用户反馈「拒绝虚构引用」**：不应将具体文件引用替换为模糊的「相关章节」注记。
- **恢复被删除文件**：使用 git 恢复已删除的 `docs/archive/` 和 `docs/reference/` 目录，保留原始取证证据。
- **保留原始引用**：撤销对 DESIGN.md、PRODUCTION.md、OPEN_ITEMS.md 等文件的引用修改，恢复指向实际文件的引用。

### 变更

- 恢复 `docs/archive/`（123 个文件：取证证据、截图、PDF、提取文本）
- 恢复 `docs/reference/`（159 个文件：原始取证包、外部审计文档、脚本）
- 撤销对以下文件的引用修改，恢复原始指向实际文件的引用：
  - `DESIGN.md`
  - `PRODUCTION.md`
  - `OPEN_ITEMS.md`
  - `REFERENCE_CONNECTOR.md`
  - `REFERENCE_SCHEMATIC.md`
  - `AUDIT_HISTORY.md`
- 更新 `README.md`：添加 `archive/` 和 `reference/` 目录说明

### 关键数据

- **恢复文件数**：282 个（archive/ 123 + reference/ 159）
- **撤销引用修改**：36 处 `docs/reference/` 路径、11 处 `docs/archive/` 路径、3 处已删除设计文件路径

### 提交

- `8d60719` 恢复 archive 和 reference 目录，撤销虚构引用

---

## 2026-09-29 - #3 - 全面清扫删除文件引用

### 决策

- **删除 DOC_CLASSIFICATION.md**：归档体系已删除，分类清单不再需要。
- **清理所有指向已删除文件的引用**：更新指向归档/参考目录的引用到合并后的文档（REFERENCE_CONNECTOR.md、REFERENCE_SCHEMATIC.md、AUDIT_HISTORY.md）。

### 变更

- 删除 `DOC_CLASSIFICATION.md`（归档体系已删除，不再需要分类清单）
- 更新 `DESIGN.md`：移除对已删除归档文件的引用，更新参考资料指向合并后的文档
- 更新 `PRODUCTION.md`：移除「归档引用」章节，更新阻抗要求引用
- 更新 `OPEN_ITEMS.md`：移除「归档引用」章节，更新 13 处 `docs/reference/` 路径到合并后的文档
- 更新 `REFERENCE_CONNECTOR.md`：更新 14 处 `docs/reference/` 路径为相对路径
- 更新 `REFERENCE_SCHEMATIC.md`：更新 5 处 `docs/reference/` 路径，标注已删除文件内容已合并
- 更新 `AUDIT_HISTORY.md`：移除「待归档」状态标记
- 更新 `README.md`：反映 11 个文件的新结构

### 关键数据

- **删除文件引用**：36 处 `docs/reference/` 路径、11 处 `docs/archive/` 路径、3 处已删除设计文件路径
- **更新文件**：README.md、CHANGELOG.md、AUDIT_HISTORY.md、DESIGN.md、PRODUCTION.md、OPEN_ITEMS.md、REFERENCE_CONNECTOR.md、REFERENCE_SCHEMATIC.md、BOM.md、JLC_ORDER_CHECKLIST.md

### 提交

- `02b668c` 清理归档引用
- `9b252e3` 更新 `docs/reference/` 路径
- `c81584b` 清理 REFERENCE_* 中的删除文件引用
- `08f395d` 更新 REFERENCE_PLANE_CONTINUITY_EVALUATION 引用
- `385a94d` 更新 README 反映 11 文件结构

---

## 2026-09-29 - #2 - 文档结构大重组（39 → 11 文件）

### 决策

- **活跃文档压缩至 11 个**：从 39 个活跃文件 + 8 个目录压缩为 11 个文件 + 3 个目录。
- **取证文件合并后删除原始包**：7 个连接器取证文件合并为 `REFERENCE_CONNECTOR.md`，原理图取证合并为 `REFERENCE_SCHEMATIC.md`，原始取证包已删除。
- **审计原始文档提炼后删除**：9 轮外部审计关键发现提炼到 `AUDIT_HISTORY.md`，原始审计文档已删除。

### 变更

- 合并 7 个连接器取证包 → `REFERENCE_CONNECTOR.md`，原始取证包已删除
- 合并原理图 parity 修复 → `REFERENCE_SCHEMATIC.md`，原始取证包已删除
- 提炼 9 轮外部审计关键发现 → `AUDIT_HISTORY.md`，原始审计文档已删除
- 合并 13 个生产参考文件、4 个设计参考文件、2 个已完成计划到现有文档，原始文件已删除
- 创建 `CHANGELOG.md`（本文件）和 `AUDIT_HISTORY.md`
- 重写 README.md 索引，更新 DESIGN.md/PRODUCTION.md/OPEN_ITEMS.md
- 删除空目录：reference/、verification/、mechanical/、plan/、archive/

### 关键数据

- **活跃文档**：11 个（README、CHANGELOG、AUDIT_HISTORY、REFERENCE_MATRIX、REFERENCE_CONNECTOR、REFERENCE_SCHEMATIC、DESIGN、BOM、PRODUCTION、JLC_ORDER_CHECKLIST、OPEN_ITEMS）
- **资产文件**：4 个 SVG（人工装配图、转接件尺寸图）
- **目录数**：3 个活跃目录（design、production、tracking）+ assets/

### 提交

- `b06b748` 创建 CHANGELOG.md
- `9a5fd3d` 创建 DOC_CLASSIFICATION.md
- `46e1c42` 创建 AUDIT_HISTORY.md
- `e59d6e7` 初步更新 README.md
- `81ba720` 归档外部审计轮次
- `f09d26a` 合并连接器取证包
- `fff14f2` 完成全部归档、合并、README 重写

---

## 2026-09-29 - #1 - R9 审计收官

### 决策

- **3.0A 设计预算超规范 Socket 3 授权值 20%**（PCI-SIG 规定 9 针支持 ≤2.5A，本项目设计预算 3.0A），用户拍板维持 3.0A，接受超出规范事实。依据：连接器实测能力大于规范保守值。若首板实测 r_c < 18.32 mΩ，则必须限持续负载 ≤2.5A。
- **R9-① 双馈入落地**（commit `3e5088f`）：In1.Cu 1.6mm 主干 + F.Cu 0.6mm 短段 + 2 过孔，峰值单针从 0.5804A（116%）降至 0.4561A（91.2%）。

### 变更

- 修正文档中「同厂插座实测典型 30 mΩ」措辞 → 「内部工程估计，无厂商来源」（共 7 处，commit `cd81524` + `4f257a1`）
- 添加 3.0A 定案显式前提：`R_c > 18.32 mΩ`（commit `80e863c`）

### 调研结论

- **R9-⑤ 行业调研**：接触电阻只公布 maximum（55/20 mΩ = 75 mΩ worst case），从不给 typical。PCI-SIG/Foxconn/Amphenol 三家数值和标准号完全相同。测试方法点名外部标准 EIA-364-23/70/21/20。
- **电流额定 per-pin 是行业通则**，但厂商按系列上调：Amphenol Gen 5 = 1A，TTI = 0.75A，PCI-SIG 基线 = 0.5A。

### 关键数据

- **各针电流分布（r_c=30 mΩ）**：峰值 0.4561A（pin 74），谷值 0.2682A（pin 14），极差 1.7x，全部 9 针低于 0.5A 额定。
- **3.0A 定案依赖**：`R_c > 18.32 mΩ`。首板实测触点电阻是唯一收口动作。

### 提交

- `3e5088f` R9-① 端侧第二馈入落地
- `cd81524` 修正接触电阻来源标注
- `4f257a1` 完成剩余 5 处修正
- `80e863c` 记录 R9-⑤ 调研结论

---

<!-- 
新条目添加在此处，最新的在最上面。
格式：
## YYYY-MM-DD - #序号 - 标题

### 决策
- ...

### 变更
- ...

### 调研结论
- ...

### 关键数据
- ...

### 提交
- commit hash 描述
-->
