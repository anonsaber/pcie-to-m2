# 第四轮外部审核 · 证据包与待裁决项预案（2026-09-15）

> 任务：`01a0a4c6`「第四轮外部审核：证据落盘 + 待裁决项的可执行预案（严格不改设计）」
> 本文档及其同级文件**均为新增文档**；本任务**未改动任何设计 / 封装 / 库 / 原理图 / `.kicad_pro` 文件**。
>
> **2026-09-15 后续（状态更新，D类）**：负责人已就 4 条作出裁决——① 做、② 只记录待定、③ 维持并要求书面答复、④ 做。① 与 ④ 已分别由整改⑪（`9849566`）、整改⑫（`5ae347c`）执行完毕；②（预案 B）按裁决不执行；③ 的书面答复见 `RESPONSE_RPEDET1_2026-09-15.md`。故下文凡写「未执行 / 均未改动设计」的表述，均指**本包写入时（`3d12c03`）**的状态，**不再代表当前状态**；当前状态以 `docs/tracking/OPEN_ITEMS.md`「第四轮外部审核评估」节为准。

---

## 1. 性质与来源

| 项 | 内容 |
| --- | --- |
| 审核名称 | 第四轮外部审核 |
| 条目数 | 4 条 |
| 到手方式 | 由项目负责人转交（粘贴文本），非审核方原始附件 |
| 本仓是否持有原文 | 否。本仓只有转交文本的摘录与复核实测记录 |
| 复核主体 | 复核（`01a07f1e`），本轮由 `01a0a4c6` 继续做「证据落盘 + 预案」 |
| 写入时 HEAD | `3d12c03`（写入前请以 `git rev-parse HEAD` 复核） |
| 本任务对设计的改动 | 无 |

**来源限定**：本包中的所有「审核意见」转述均来自负责人转交文本；本仓**没有**该审核的原始报告、原始测量脚本或原始数据文件。因此本包只做两件事：

1. 把我方**可复现的实测证据**落盘（`extracts/`）；
2. 为**待裁决项**写好**可执行预案**（`PLAN_*.md`），供负责人裁决后另行开工。

任何「审核方数字」若无本仓实测支撑，本包一律标注为**转述**，不当作事实。

---

## 2. 审核条目清单（转述）

| # | 条目 | 审核方主张（转述） | 我方既有裁决 |
| --- | --- | --- | --- |
| ① | courtyard 与库一致性 | 本板大面积缺 courtyard；部分无源件引用了全局库但与库中几何不符，本地存在可替代副本 | 见 `docs/tracking/OPEN_ITEMS.md` §第四轮①（**已裁决「做」并完成**，整改⑪ `9849566`） |
| ② | SW 走线散热 | SW 节点走线偏长/偏窄，建议加宽或缩短 | 已评估、**决定不实施**（`docs/archive/declined_optimizations/SW_NODE_AND_RPEDET1_DECLINED_2026-09-15.md`） |
| ③ | RPEDET1 | 「以后精简物料可考虑不装，不是 PCIe 基本功能必需」 | **必须贴装**，与审核意见**冲突**，维持原裁决 |
| ④ | CLKREQ# 接地 | 关注 `J2.52 CLKREQ#` 被直接接地 | **已裁决「做」并完成**（整改⑫ `5ae347c`）：收紧原理图注记措辞 |

---

## 3. 计数更正：19 → 18

| 说法 | 数值 | 含义 |
| --- | --- | --- |
| 复核稿/审核稿曾写「19 个无源器件引用全局库」 | **应为 18** | 板内**实例数** |
| `libraries/Custom.pretty/0603_review_*.kicad_mod` | 19 | **文件数**（与板内实例数不是同一个量） |

实测（本包 `extracts/pads_board_vs_official_lib_2026-09-15.txt` §1、§5）：

```
板内封装总数                                    : 27
引用官方全局库的实例数                          : 18
libraries/Custom.pretty 中 0603_review_* 文件数 : 19
板内 FPID 指向 0603_review_* 的实例数           : 0
```

**结论**：以 **18** 为准。19 是库文件数量，两者恰好差 1，容易混淆，本包显式更正并给出计数命令。

---

## 4. 对审核文本的 4 处更正/限定

复核过程中发现审核转述与实测有出入，逐条列出，避免后续按错误前提整改。

| # | 审核转述 | 实测 | 影响 |
| --- | --- | --- | --- |
| 4.1 | 本仓已有「板内 vs 库」的一致性比对 | 现有比对（`tools/verify_j2_library_equivalence.py`、`docs/reference/m2_j2_land_pattern/J2_library_scan_2026-09-15.md`）**只覆盖 9 个引用本地库的实例**，不含这 18 个全局库无源件 | 不能据此认为这 18 个已比对过 |
| 4.2 | 这 18 个只是命名/图形差异 | 是**真实铜层差异**：焊盘尺寸、间距、`roundrect_rratio` 均不同 | 「从库更新封装」会**改变铜层**，不可直接执行 |
| 4.3 | 本地副本可直接替换 | 19 个本地 `0603_review_*` 文件中，只有 10 个存在与板内**焊盘定义完全一致**的副本；8 个位号没有 | 改指必须**逐位号**比对 |
| 4.4 | 缺 courtyard 是个别封装问题 | 27 个封装中**只有 J2 有 `F.CrtYd`**，26 个没有 | 这是全板级状态，需整批处理，见 `PLAN_A_courtyard_2026-09-15.md` |

---

## 5. 本轮新增事实（本包实测，非转述）

以下 4 条是本次落盘过程中**新测出**的事实，已写入 `extracts/`，供裁决与后续整改使用。

### 5.1 板内 18 个实例的来源可被 UUID 唯一指认

板内每个焊盘的 UUID 都会**逐字**出现在某个本地库文件的原始文本中，且一个实例的**全部**焊盘 UUID 只命中**一个**文件；命中文件名与位号一一对应（`C1`→`0603_review_C_M2_1`、`CSS1`→`0603_review_CSS`、`RPEDET1`→`0603_review_R_PEDET` …）。

18/18 全部命中。说明这 18 个实例是**在本地副本的基础上建立、之后被改为引用全局库**，而不是从厂商库直接放置。→ 详见 `PLAN_B_library_refs_2026-09-15.md`。

> 方法说明：不能用 `pcbnew.FootprintLoad()` 做 UUID 比对，因为它在载入库封装时会**重新分配** UUID；本包改为直接匹配 `.kicad_mod` 原始文本。

### 5.2 「焊盘定义完全一致」的本地副本只有 10 个位号

按 `pad 号 + at(x,y,rot) + size(x,y) + 形状 + roundrect_rratio + 层集合` 逐项比对（与 DRC 的比较口径一致，均为封装局部坐标）：

| 分组 | 位号 | 数量 |
| --- | --- | --- |
| 存在焊盘定义完全一致的本地副本 | `CBOOT1`、`CCOMP1`、`CSS1`、`DACT1`、`RACT1`、`RCOMP1`、`REN1`、`RFB1`、`RFB2`、`RPEDET1` | **10** |
| 不存在（需新建/更新本地封装） | `C1`、`C2`、`C3`、`C4`、`CIN1`、`CIN2`、`COUT1`、`COUT2` | **8** |

对本仓已记录的「12 个有同几何副本」的**细化**：那 12 个按**焊盘尺寸**确实同族（`1.00×0.60`），但其中 `C3`、`C4` 的板内焊盘与同名副本在 `at` 轴向上不同（板内 `C3/C4` 的副本不匹配），按**完整 pad 定义**（含存储的 pad 角度）只有 **10** 个可零改动改指。差异是「同尺寸」与「同定义」的区别，不是矛盾。

### 5.3 只改 `lib_id` 不能消除 `lib_footprint_mismatch`

在**工程副本**（`/tmp/audit5`）上把 18 个位号的 `lib_id` 全部改指到各自同名本地副本，重跑 `kicad-cli pcb drc --severity-all`：

```
整改前：51 = missing_courtyard 26 + lib_footprint_mismatch 23 + npth_inside_courtyard 2
仅改 lib_id 后：仍为 51；18 条的 lib_footprint_mismatch 仍在，只是库名从全局库变成 Custom
```

进一步在副本上把板内封装回写为本地 `.kicad_mod`（去 `(net ...)`、去封装级 `(at ...)`）后重跑，`lib_footprint_mismatch` 仍为 23。

**原因实测**：现有 `libraries/Custom.pretty/0603_review_*.kicad_mod` **本身不是规范库封装**，而是「板内转储」——它们内部带有 `(net 1 "GND")` 这类网络信息与封装级 `(at x y)`。因此该告警的消除**不是焊盘几何问题**，还取决于本地库文件本身的规范化。

**结论**：改指动作必须与「用 KiCad 的库更新流程把库文件规范化」一起做，并且**必须用重跑 DRC 来验收**，不能凭焊盘几何推断。→ 写入 `PLAN_B_library_refs_2026-09-15.md` 的验收条件。

> 上述实验全部在 `/tmp` 副本中进行；本仓零改动。

### 5.4 `npth_inside_courtyard` 的 2 条来自 `H6`/`H7` 落在 `J2` 的 courtyard 内

```
[npth_inside_courtyard] @(26.8500 mm, 24.0000 mm): NPTH pad of H6
                        @(25.3500 mm, 14.0000 mm): Footprint J2
[npth_inside_courtyard] @(26.8500 mm,  4.0000 mm): NPTH pad of H7
                        @(25.3500 mm, 14.0000 mm): Footprint J2
```

这是**既有状态**，与 `PLAN_A` 直接相关：若给 `H6`/`H7` 补 courtyard，会与 `J2` 的 courtyard 重叠，触发 `courtyards_overlap`（本仓为 **error**）。预案 A 必须显式处理这一冲突。

---

## 6. RPEDET1：维持原裁决（登记）

| 项 | 内容 |
| --- | --- |
| 审核意见（转述） | 「以后精简物料可考虑不装，不是 PCIe 基本功能必需」 |
| 本仓裁决 | **必须贴装** |
| 依据 | `docs/reference/m2_pin69_pedet/PEDET_forensics_report.md`；PCI Express M.2 Spec §3.3.4.2；congatec AN43 p14（上拉由平台侧提供，本卡即平台侧） |
| 本轮是否附新原始依据 | 否 |
| 处置 | **维持原裁决，本轮不做任何动作**。若将来确要 DNP，只能作为显式合规偏离单独记录并取得负责人批准 |

本条目**不进入**预案清单（无待办）。

**2026-09-15 追加**：项目负责人裁决「维持，并出具给审核人员的书面理由」。答复已落盘为 `RESPONSE_RPEDET1_2026-09-15.md`（可直接转交审核方），内含规范原文（M.2 Spec §3.3.4.2 / Table 33–35 / §5.3 / §3.3 平台视角声明）与 congatec AN43 p14 引文，并正面回应「功能上不是必需」这一判断为何推导不出「可以不装」。**该答复不改动任何设计。**

**自包含要求（项目负责人 2026-09-15）**：该答复**不得指向本仓库任何文档**——审核人员手上没有本仓库。故答复正文已去除全部内部路径（`docs/**`、`extracts/`、`screenshots/`、`.kicad_pcb`/`.kicad_sch`、`tools/**`、sha256 等），改为在信内直接给出原文引文，并只援引**可独立获取的公开出处**（PCI-SIG 规范 + congatec AN43 公开下载地址）。本仓库内的取证材料（`../m2_pin69_pedet/`）仅作为**我方内部留档**，供本答复被追问时自查，不随信发出。

---

## 7. 原始抽取（`extracts/`，写入后不再修改）

| 文件 | 内容 | sha256 |
| --- | --- | --- |
| `extracts/drc_severity_restore_2026-09-15.txt` | 在 `.kicad_pro` **副本**上把 4 条规则恢复为 `warning` 后，`kicad-cli pcb drc --severity-all` 的**原始报告全文**（51 条 = 26 + 23 + 2） | `8b124bd5294ab1c358ce9c310b50804cfc79861ea9081f0c6e59c7ba429e2ea4` |
| `extracts/pads_board_vs_official_lib_2026-09-15.txt` | 板内 18 个实例焊盘 vs 官方全局库；本地 `0603_review_*` 全部 19 个文件焊盘；焊盘 UUID 溯源；改指可行性逐位号比对；计数 | `23d5455f742035eb4b0e920c957ac6b3eb9fd453c47be1b2e2995d2f2335f318` |
| `extracts/courtyard_sizes_suggested_2026-09-15.txt` | 预案 A 附录：26 个缺 courtyard 封装的焊盘外包尺寸与建议 `F.CrtYd` 矩形（脚本 `plan_a_courtyard_sizes.py`） | `6fd9326097ee48d55e438836812204f39eb287e68562cb075330fd655ee10ed6` |
| `extracts/review_38187e7_2026-09-16.md` | 红队外部审计动铜改动（`38187e7`）的复核证据：前后生产 Gerber 逐字节 diff、钻孔/过孔、高速长度实测、门禁重跑、改动范围判断 | 新文件，无基线哈希 |
| `CHECKSUMS_datasheets_2026-09-16.md` | `datasheet/` 与 `datasheets/` 双目录全部 PDF 的 sha256 登记；3 份同内容重复副本识别；**2026-09-16 合并执行记录**（保留复数 `datasheets/` 为唯一目录，单数目录已删除） | 新文件 |

`extracts/` 为**原始抽取**：只做「把脚本输出原样落盘」，不做二次编辑；一旦写入不再修改，后续更正以新增文件的方式追加。

---

## 8. 复现方式

环境变量（与仓库既有约定一致）：

```bash
export PCIE_M2_KICAD_PYTHON=1
export PCIE_M2_KICAD_CLI=/usr/bin/kicad-cli
export PCIE_M2_KICAD_ROOT=/usr/share/kicad
export PCIE_M2_KICAD_SYMBOLS=/usr/share/kicad/symbols
```

### 8.1 抽取 A（焊盘几何 / UUID 溯源 / 改指可行性）

```bash
cd <repo>
PCIE_M2_KICAD_PYTHON=1 python3 docs/reference/external_audit_round4/collect_evidence.py \
    > docs/reference/external_audit_round4/extracts/pads_board_vs_official_lib_2026-09-15.txt
```

只读：仅读取 `.kicad_pcb` / `.kicad_mod` 文本，不写任何设计文件。

### 8.2 抽取 B（严重度恢复后的原生 DRC）

```bash
# 1) 项目副本，绝不在本仓操作
rm -rf /tmp/audit4 && cp -r <repo> /tmp/audit4 && rm -rf /tmp/audit4/.git
# 2) 在副本的 PCIe_to_M2.kicad_pro 的 board.design_settings.rule_severities 中把
#    missing_courtyard / pth_inside_courtyard / npth_inside_courtyard / lib_footprint_mismatch
#    由 ignore 改为 warning（其余规则不动）
# 3) 跑原生 DRC
/usr/bin/kicad-cli pcb drc --severity-all --format report \
    -o /tmp/audit4/PCIe_to_M2-drc.rpt /tmp/audit4/PCIe_to_M2.kicad_pcb
```

两次独立运行均为 51 条（仅报告头时间戳不同）；在基线 `4861609` 上同样得到 51 条。

### 8.3 参考

- 规则值复核：`PCIE_to_M2.kicad_pro` → `board.design_settings.rule_severities`
- 既有评估记录：`docs/tracking/OPEN_ITEMS.md` §第四轮外部审核评估
- 工具：`docs/reference/external_audit_round4/collect_evidence.py`

---

## 9. 待裁决项的预案（不改设计）

| 预案 | 文件 | 对应条目 | 是否触碰设计 |
| --- | --- | --- | --- |
| A | `PLAN_A_courtyard_2026-09-15.md` | ① courtyard | **已执行**（commit `9849566`，整改⑪）→ 结果见 `RESULT_A_courtyard_2026-09-15.md`；仅加 `F.CrtYd` 图形 |
| B | `PLAN_B_library_refs_2026-09-15.md` | ① 库一致性 | **未执行**（负责人 2026-09-15 裁决「只记录、待定」）；执行时会改 `lib_id` 与本地库文件 |
| C | `PLAN_C_clkreq_note_2026-09-15.md` | ④ CLKREQ# | **已执行**（commit `5ae347c`，整改⑫）→ 结果见 `RESULT_C_clkreq_note_2026-09-15.md`；仅原理图注记文字 |

三份预案均为**可执行方案 + 验收条件**。**A 已执行**（结果与逐项复核见 `RESULT_A_courtyard_2026-09-15.md` 与 `docs/tracking/OPEN_ITEMS.md`「① 完成登记」）；**B 按裁决不执行**（只记录待定）；**C 已执行**（见 `RESULT_C_clkreq_note_2026-09-15.md` 与 OPEN_ITEMS「④ 完成登记」）。

配套只读脚本：

| 文件 | 用途 |
| --- | --- |
| `collect_evidence.py` | 生成抽取 A（焊盘几何 / UUID 溯源 / 改指可行性） |
| `plan_a_courtyard_sizes.py` | 生成预案 A 附录的 courtyard 建议尺寸 |

---

## 10. 边界与不变式

1. 本任务**未改动**任何 `.kicad_pcb` / `.kicad_sch` / `.kicad_pro` / `libraries/**` / `fabrication/**`。
2. 仓库在任务结束时，除 `docs/reference/external_audit_round4/` 下的新增文件外，无其他改动。
3. `extracts/` 内文件为原始抽取，写入后不再修改。
4. 文中所有数字均可在本包脚本或 `extracts/` 中复算；转述内容已显式标注。
5. 预案 A/B/C 均**不得**在本包内执行；获批后各自单独开任务，并附「更改前后 Gerber / 几何差异」证据。

---

## 11. 本次落盘时的门禁结果（HEAD `3d12c03`）

环境变量：`PCIE_M2_KICAD_PYTHON=1`、`PCIE_M2_KICAD_CLI=/usr/bin/kicad-cli`、`PCIE_M2_KICAD_ROOT=/usr/share/kicad`、`PCIE_M2_KICAD_SYMBOLS=/usr/share/kicad/symbols`。

| # | 门禁 | 退出码 |
| --- | --- | --- |
| 1 | `tools/verify_export_ready.py` | 0 |
| 2 | `tools/audit_manufacturing_claims.py` | 0 |
| 3 | `tools/verify_outline_sync.py` | 0 |
| 4 | `tools/audit_jlc_dfm_constraints.py` | 0 |
| 5 | `tools/audit_external_pinmap.py` | 0 |
| 6 | `tools/audit_j2_orientation.py` | 0 |
| 7 | `tools/verify_2280_adapter_sync.py` | 0 |
| 8 | `tools/verify_j2_library_equivalence.py` | 0 |
| 9 | `tools/audit_reference_continuity.py` | 0 |
| 10 | `tools/audit_buck_footprint_thermal.py` | 0 |
| 11 | `tools/audit_high_speed_lengths.py` | 0 |
| 12 | `tools/audit_j1_dummy_no_copper.py` | 0 |
| 13 | `tools/audit_documented_bom.py` | 0 |
| 14 | `tools/verify_schematic_pcb_parity.py` | 0 |
| 15 | `tools/audit_document_drift.py` | 0 |

14/14 PASS。`verify_schematic_pcb_parity`：`components=22; schematic pins=178; connected=141; net mismatches=0; J2 M-key contacts=67 (1-58,67-75); allowed PCB-only items=H3,H4,H5,H6,H7`。

> **注（2026-09-16 增补）**：上表原为外部审计当日 14 门基线；第 15 门 `audit_document_drift` 系事后按复盘结论新增（LAYOUT.md 锁定 skew 值 vs 实测对比），**首次运行 PASS（9 对偏差均在 ±0.001 mm 容差内）**，已注册进 `tools/generate_manufacturing_preview.py` 的 AUDITS。

补充（本仓全默认规则）：

```
kicad-cli pcb drc --refill-zones --severity-all : 0 violations / 0 unconnected
kicad-cli sch erc --severity-all                : 0 violations
```

> 运行以上命令**不会**改动本仓文件（已用 `git status` 复核：除本包新增文件外无改动）。
