# RESULT_SEVENTH_2026-09-17 — 第七轮外部独立审计：复算核验结论与整改落盘（2026-09-17）

> **结论一句话**：审计方 3 项指控——**CPL 坐标漂移（F1）**、**BOM 封装名（F3）**、**courtyard 偏差（F2）**——经项目负责人逐项独立复算核验后，**F1/F3 的实质对象是 `bom/` 下被 `.gitignore` 排除、可再生的本地预览快照，而非受控交付物；在取证时刻快照确实落后于当前 PCB，但该缺陷已由 09-17 03:37 重新生成消除，且本次整改新增第 15 道门禁（BOM/CPL 预览漂移自检）防止再次发生。F2（courtyard 未并入焊盘外包）是真实的设计文件缺陷，已由 R7-① 修回「本体∪焊盘外包+margin」口径并验收。** 审计方「电气与机械设计可以进入小批验证性打样」的结论经我方全门复跑后**独立复现一致**：15 道 AUDITS 门禁 + 第 16 道本体包络门禁全部 PASS，ERC 0/0，DRC 仅 4 条 H6/H7 定位孔既有基线警告、0 error，且 R7-① 改动后 13 层生产 Gerber 几何零漂移。
>
> **本次提交链**（3 个 commit，anonsabr 归因）：
> 1. `4f220c4` — **R7-① courtyard 整改**：CSS1/L1/U1 三个封装 `F.CrtYd` 库+板内同步修回「本体∪焊盘外包+margin」口径（高密度区允许焊盘并集 margin 0），`courtyards_overlap`=0、`lib_footprint_mismatch`=0、第 16 道 PASS、13 层生产 Gerber 几何零漂移。
> 2. `96a07b0` — **R7-② 预览漂移自检**：`generate_manufacturing_preview.py` 新增 `check_bom_cpl_drift()`（DRC/ERC 门禁前先比对 8 个漂移敏感位号，快照陈旧→非零退出；无快照→PASS 建基线），`generate_jlc_bom_cpl.py` 调用前移到 DRC 之前；新增独立门禁 `tools/audit_bom_cpl_drift.py`（AUDITS 14→15）；`PRODUCTION.md` 补 gitignore 快照注记。
> 3. 本提交 — **R7-③ 自包含答复 + 证据包 + OPEN_ITEMS 登记**（本目录 + `OPEN_ITEMS.md` 第七轮章节）。
>
> 复跑基线：HEAD 工作树（第 16 道门禁 PASS、15/15 AUDITS PASS、ERC 0/0、DRC 4w/0e、13 层生产 Gerber 几何零漂移）。

## 一、审计方 3 项指控 vs 独立复算核验

### F1 — CPL 坐标漂移（CSS1 旧 (10.9,−11.4) vs 当前 (12.3,−12.2)）
- **复算**：审计指出的旧坐标位于 `bom/jlc_preview_current/`，该目录被 `.gitignore` 排除、**不追踪、可再生**（`git ls-files bom/` 输出 0 行）。受控贴装交付物是 `docs/production/BOM.md`，其中 CSS1 早已是 `Production:PCIE_M2_CSS1@20260916`、(12.3,−12.2)、0°、Top，与当前 PCB 一致。
- **取证时刻快照确实旧**：快照在 round-6 ①（a889e10，CSS1 搬到 12.3,12.2）后长期未刷新，直到 09-17 03:37 重新生成。审计 09-17 取证时读到的就是那个旧值。**这个「旧」是真实存在的，不是我方复算推翻的事实**——但它的性质是「gitignored 可再生缓存未刷新」，不是「设计或受控交付物缺陷」。
- **严重性处置**：维持「下单前必须从当前 PCB 重新导出 CPL」这条审计建议（它本来就对），但把根因从「设计缺陷」更正为「gitignore 快照未刷新」，并由 R7-② 的第 15 道门禁 + 生成器调用前移**结构上杜绝再次发生**：任何 PCB 编辑后只要快照落后于当前 PCB，门禁即非零退出并点名漂移位号。
- **证据**：`extracts/cpl_bom_reconciliation_r7.txt`（SHA-256 对账 + BOM 名列 + git ls-files bom/=0 + 快照 CSS1 行 + 门禁 PASS 输出）。

### F2 — L1↔CSS1 0.55mm 包络净距 / courtyard 未并入焊盘外包
- **复算**：审计方按纯本体投影算出 L1↔CSS1 间距 0.55mm；我方第 16 道门禁 `audit_body_envelope.py` 用 `BODY_MAX_MM`→板 F.Fab→库 F.Fab→courtyard 兜底的优先级算出 +0.30mm（更保守）——**两个数都对，差别只在包络源**，不构成矛盾。但审计**正确**指出：CSS1/L1 的 `F.CrtYd` 当时未并入各自焊盘外包（CSS1 旧 ±1.10 < 焊盘 ±1.30；L1 旧 ±3.75 < 焊盘 ±4.20），使 courtyard 作为装配干涉评估代理时偏小。
- **处置（R7-①，4f220c4）**：修回三个位号 courtyard（CSS1 ±1.30×±0.70、L1 ±4.45×±3.55、U1 ±3.30×±2.60），全部对齐 0.05mm 栅格、库↔板逐坐标一致。CSS1 右缘与 U1 焊盘右缘、U1 与 CBOOT1 各有一处**合法相切**（courtyard 恰好相切、非重叠），`courtyards_overlap`=0。
- **证据**：`extracts/courtyard_before_after_r7.txt`（前后对比 + pcbnew 提取库↔板一致 + 全量两两重叠统计 0 重叠/2 相切）；`extracts/audit_body_envelope_r7.txt`（第 16 道 PASS）。

### F3 — 18 个器件 BOM 名未同步
- **复算**：实测 `docs/production/BOM.md` 第 15–29 行**全部 18 个无源件 Footprint 列已是 `Production:PCIE_M2_<ref>@20260916`**（第六轮 ③ a1b73f4 已修，与 c71f0af PCB 改指配套）。grep 统计 17 类命名封装 × 各 2 + RPEDET1 × 1 = 18 器件全覆盖。该指控**在受控交付物层面不成立**，仅对 gitignore 快照成立（与 F1 同源）。
- **处置**：无设计改动；随 R7-② 漂移自检 + 本答复向审计方澄清「BOM 名在受控交付物里已合规，快照是缓存」。
- **证据**：`extracts/cpl_bom_reconciliation_r7.txt` 第 3 项（BOM.md 命名封装列统计）。

## 二、设计可进入小批验证性打样判定（独立复现审计方结论）

| 检查 | 复算结果 | 状态 |
|---|---|---|
| 15 道 AUDITS 门禁（verify_schematic_pcb_parity … audit_bom_cpl_drift） | 逐条 exit=0，all_exit0=yes | PASS |
| 第 16 道 本体包络门禁 `audit_body_envelope` | RESULT: PASS，0 本体重叠，3 条最紧净距 | PASS |
| ERC（sch） | 0 error / 0 warning | PASS |
| DRC（pcb，`--severity-all --format json`） | **4 warning / 0 error**，4 条均为 H6/H7 定位孔既有基线（缺 courtyard / NPTH 落 courtyard），`courtyards_overlap` 不出现 | PASS（基线） |
| 13 层生产 Gerber 几何 | 改前 18e79bb vs 改后当前树，去头部元数据逐字节一致 SAME=13/DIFF=0；仅 F.Courtyard 层坐标变（不在生产层集） | 零漂移 |
| 高速对内差 / 参考地 / 端点过孔中心 | 同 `RESULT_SIXTH` 已核验项，本次仅 courtyard/快照层变更、不触碰铜，结论维持 | 维持 |

**独立复算结论：电气与机械可进入小批验证性打样——与审计方一致。** R7-①/② 改动均为 courtyard 图形层与 gitignored 快照/工具层，**不动铜、不动引脚、不改变任何电气/高速数值**，故上述高速/参考地结论全部维持。

## 三、审计方非阻断建议的映射（维持既有登记，不新增缺陷）
- 参考地换层 4.715mm、6 处参考地边缘 0.0185mm² 铜缝、扩大 DRC 规则下 2 条 GND/SW 走线端点不在过孔中心 —— 均同族于既有未收敛项 `audit_reference_continuity`（PET3 F.Cu 跨 In1 +12V）与第 15 道门禁覆盖范围，已在 `OPEN_ITEMS.md` 登记；本次不改板，量产前若收紧 DRC 自定义规则再复核。
- 仿真 `simulate_rt8296a_power.py` VREF=0.8 → 75k/24k=3.300V 与项目电源模型一致，数字正确、无需改板。

## 四、OPEN_ITEMS 登记
本仓库 `docs/tracking/OPEN_ITEMS.md` 新增「第七轮外部独立审计（2026-09-17）」章节（F1/F2/F3 各自独立复算核验 + 处置 + 非阻断建议映射 + R7-② 说明 + R7-③ 指向本目录），与本文档内容一致。
