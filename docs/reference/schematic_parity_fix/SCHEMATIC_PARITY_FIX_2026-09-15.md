# 整改⑨：原理图一致性（schematic parity）170 项按 KiCad 规范修复

日期：2026-09-15
范围：`PCIe_to_M2.kicad_pcb` / `PCIe_to_M2.kicad_sch` / `PCIe_to_M2.kicad_pro` + `tools/` 网络名口径适配
基线：`origin/main = 4861609`（本项动工时同步到的 HEAD）

> 说明：本项动工期间 lead 另有并发提交（`85591e8` 叠层 prepreg `epsilon_r` 3.91→4.1、`0c1a75b` 原理图阻抗档位注记改为免费 ±20%、`fe889e2`/`4861609` 文档与门禁），工作区已 `git pull` 到 `4861609`。本报告所有「改前」样本均从 revision `4861609` 的只读快照导出（见 §6 的 `regenerate_evidence.sh`），基线可复现且不受工作区其他成员脏文件影响。上述并发提交只涉及叠层电参数与文本注记，不改变铜箔几何或可制造图形。

---

## 0. 结论摘要

| 验收项 | 结果 |
| --- | --- |
| `kicad-cli pcb drc --schematic-parity` 四类计数 | **170 → 0**（net_conflict 141、field_mismatch 22、extra_footprint 5、footprint_symbol_mismatch 2 全清零） |
| 几何零漂移（封装/焊盘/走线/过孔/铺铜面积/网络） | **逐项一致，0 差异**（唯一改动是 H3–H7 的属性位，已逐条声明） |
| Gerber / 钻孔 对照 | 文件集合一致；归一化时间戳与 `%TO.N` 网络名注释后**逐字节一致**；几何指令行差异 **0** |
| `pcb drc --refill-zones` | violations **0** / unconnected **0** |
| `sch erc` | **0**（1 张图纸） |
| 门禁脚本（14 个） | **全部 exit=0** |
| 手法 | 全部为 KiCad 标准做法（等价「从原理图更新 PCB」+ 属性规范化），**没有**任何规则降级、检查静默或断言放宽 |

> **验收判据口径**：本项的「170 → 0」是**按审计者的方法**，即 KiCad 原生 parity
> （`kicad-cli pcb drc --schematic-parity`）的计数归零。本仓自有的
> `tools/verify_schematic_pcb_parity.py` 是另一把尺子：它对网络名做 `lstrip("/")` 归一化、
> 并以 `ALLOWED_PCB_ONLY_REFS = {H3,H4,H5,H6,H7}` 主动允许那 5 个 PCB-only 机械件，
> 因此它在动工前就已是 PASS——不能作为本项的验收依据。本项以原生 parity 为准。

---

## 1. 问题与根因

第三轮独立审计报告的 170 项 parity 告警，逐类根因如下：

| 类别 | 数量 | 根因 |
| --- | --- | --- |
| `net_conflict` | 141 | KiCad 网络名 = 「图纸层级路径 + 标签名」，根图纸路径是 `/`。本板网络名是**去掉前缀的短名**（`GND`、`+3V3`、`PET0_P`…），而原理图网表给出的是规范名（`/GND`、`/+3V3`、`/PET0_P`…）。连通性本身逐脚一致（0 项真实不一致），差异只在命名口径。 |
| `footprint_symbol_field_mismatch` | 22 | 21 个采购件封装缺 `JLCPCB` 字段；J1 封装 `Datasheet` 与符号不同（封装侧残留 `KiCad Connector_PCBEdge BUS_PCIexpress_x8/BUS_PCIexpress_x4`）。 |
| `extra_footprint` | 5 | H3–H7 仅存在于 PCB（安装孔/定位孔），未打 `board_only`，被 parity 视为「多出来的封装」。 |
| `footprint_symbol_mismatch` | 2 | J1 的 `Value` 与排除 BOM 属性在原理图侧与 PCB 侧不一致。 |

> 补充观察：KiCad 的 parity 对同一封装只报出一条字段差异。把 `JLCPCB` 补齐后，L1/U1/J2/C*/COUT* 的 `Description`/`Datasheet` 差异才会浮出来——所以字段同步必须做**全量**，不能只补被点名的那一项。

---

## 2. 修复方案（逐类）

### 2.1 H3–H7：`board_only` + 排除 BOM + 排除坐标文件

安装孔与 M.2 定位孔是 PCB 的机械特征，不是原理图器件也不是采购件。KiCad 的标准表达就是封装的
`board_only`（"Not in schematic"）位，配合「排除 BOM / 排除坐标文件」。

* 修复前：H3/H4/H5 `attr = 0`；H6/H7 `attr = 12`（排除 BOM + 坐标，缺 `board_only`）
* 修复后：H3–H7 全部 `attr = 28` = `board_only | exclude_from_pos_files | exclude_from_bom`
* **顺序**：必须先设 `board_only`，否则任何一次「从原理图更新 PCB」都会把 H3–H7 当多余封装删掉。本次为脚本化改造，已按此顺序（先属性、再字段、最后网络名）执行，脚本注释中亦写明该约束。

### 2.2 字段同步（以原理图为准）

对**每一个**有对应符号的封装，把符号侧字段同步到封装：`Value`、`Datasheet` 以及全部自定义字段（`JLCPCB` 等）。
这正是「从原理图更新 PCB」的字段更新步骤。

* 新增 `JLCPCB` 属性：21 个采购件
* `Datasheet` 对齐：J1（清掉封装侧残留的库名注记）、L1、U1 等
* `Description` 反向回填：6 个封装上人工撰写的制造/选型说明（如 `TDK C2012X5R1C226KT000E…`）**没有**被清掉，而是回填到对应符号的 `Description` 字段，做到两侧一致且**信息零丢失**
* 未触碰 `Description` 之外的任何封装文字，也未删除封装上任何多余属性

### 2.3 网络名口径（141 项）

**采用 KiCad 规范存法**：PCB 网络名统一为原理图网表给出的完整名（根图纸前缀 `/`），
等价于「从原理图更新 PCB」的产物。

* PCB：690 处 `(net "…")` 引用由短名改为规范名（34 个网络）
* `.kicad_pro`：`netclass_patterns` 同步加前缀（`+12V`→`/+12V`、`PET*`→`/PET*` 等 6 条）。
  ⚠ 这一步不能省：实测 KiCad 的 netclass 模式是**按完整网络名**匹配的，只改网络名不改模式会让网络类静默掉档。
  修复后逐网络核对网络类归属与改前完全一致（`Power` / `PCIE_DIFF` / `Default` 分配逐一相同）。

**为什么不用「把原理图标签改成全局标签」这条捷径**：那样确实能让网表吐出短名、且不用动 PCB，但方向是反的
（让原理图去迁就一块手工生成、从未走过同步流程的板），而且全局标签在原理图上会渲染成旗标，属可见的呈现退化。
本项选择的方向是「原理图 → PCB」，即 KiCad 的权威方向。

### 2.4 J1（PCIe 板边金手指）属性对齐

判定依据与结论：

* **属性**：J1 是 PCB 自身的金手指（CEM 板边结构），**不是采购件**，不应进 BOM/CPL。PCB 侧本来就排除了
  BOM 与坐标文件，是原理图侧没标。因此改**原理图**：符号 `in_bom yes → no`。
* **Value**：原理图侧原为 `PCIe_x4_Edge`，PCB 侧为 `PCIe_x8_mech_x4_active_edge`。
  按 `EXPORT_GUIDELINES.md`「以 PCB 最终实物为准」，且生产板准备脚本
  （`tools/prepare_production_board.py`）本就强制写入后者、封装库条目名也为
  `Production:PCIe_x8_mech_x4_active_edge_candidate`，故把**原理图符号 Value**对齐为
  `PCIe_x8_mech_x4_active_edge`（不改 PCB 侧，避免将来「从库更新封装」把差异带回来）。
* J1 的 Value 文本不参与 Gerber，也不进 BOM/CPL，因此该对齐不产生任何制造输出变化（本文 §4.3 已证）。

---

## 3. 变更清单

| 文件 | 改动 |
| --- | --- |
| `PCIe_to_M2.kicad_pcb` | 690 处网络引用加根图纸前缀；21 个封装新增 `JLCPCB` 属性；J1/L1/U1 等 `Datasheet` 对齐；H3–H7 属性位 |
| `PCIe_to_M2.kicad_sch` | J1 `in_bom no`、J1 `Value` 对齐；6 个符号回填 `Description` |
| `PCIe_to_M2.kicad_pro` | 6 条 `netclass_patterns` 加前缀 |
| `tools/fix_schematic_parity.py` | 新增：上述修复的可复跑脚本（dry-run 默认，`--apply` 落盘，幂等） |
| `tools/kicad_net_names.py` | 新增：网络名口径适配器（`find_net` / `short_net` / `net_of`） |
| `tools/verify_net_rename_zero_drift.py` | 新增：几何/连接零漂移证明工具（支持 `--declare` 显式声明元数据改动） |
| `tools/compare_gerber_exports.py` | 新增：Gerber/钻孔 导出对照工具（时间戳与网络名注释归一化 + 三类差异分类） |
| `docs/reference/schematic_parity_fix/extracts/regenerate_evidence.sh` | 新增：一键复现全部验收证据（从基线 revision 取只读快照导出「改前」样本） |
| `tools/*.py`（42 个） | `board.FindNet(x)` → `find_net(board, x)`；`item.GetNetname()` → `net_of(item)`。**断言未放宽**，仍为逐字相等，只是先按 KiCad 规则去掉根图纸前缀 |
| `docs/tracking/SCHEMATIC_PARITY_REVIEW.md`、`docs/production/BOM_CROSSCHECK.md`、`docs/tracking/OPEN_ITEMS.md` | 同步文档口径 |

> 说明：`tools/` 下的历史一次性脚本（`route_*` / `add_ground_*` / `apply_jlc_dfm_round*` 等）也一并做了同样适配，
> 使其在网络名口径迁移后仍然可复跑；其行为语义不变。

---

## 4. 验收证据

### 4.1 parity 四类计数

```
改前：net_conflict 141 / footprint_symbol_field_mismatch 22 / extra_footprint 5 / footprint_symbol_mismatch 2 = 170
改后：0 / 0 / 0 / 0 = 0
```
明细见 `extracts/parity_before_2026-09-15.txt`、`extracts/parity_after_2026-09-15.txt`。

### 4.2 几何零漂移

`tools/verify_net_rename_zero_drift.py --before-rev 4861609 --after PCIe_to_M2.kicad_pcb --declare H3.attr … H7.attr`

| 指标 | 改前 | 改后 | 差值 |
| --- | --- | --- | --- |
| 封装数 | 27 | 27 | 0 |
| 焊盘数 | 183 | 183 | 0 |
| 走线段数 | 456 | 456 | 0 |
| 走线总长 | 2184.351561 mm | 2184.351561 mm | 0.000000 |
| 过孔数 | 88 | 88 | 0 |
| 铺铜区数 | 6 | 6 | 0 |
| 铺铜填充面积 | 6131.679898 mm² | 6131.679898 mm² | 0.000000 |
| 网络数 | 34 | 34 | 0 |

封装位置/朝向、每条走线（层/网络/宽度/两端坐标）、每个过孔、每个铺铜区、每个焊盘（含所属网络）
**逐项签名一致**；逐层逐网络的走线长度表也完全一致。

唯一改动是属性位（非几何、非连接），已逐条显式声明：

```
H3.attr: 0 → 28   H4.attr: 0 → 28   H5.attr: 0 → 28
H6.attr: 12 → 28  H7.attr: 12 → 28
```

完整输出见 `extracts/zero_drift_2026-09-15.txt`。

### 4.3 Gerber / 钻孔 对照

改前（`4861609` 快照）与改后各导出一次，25 个 Gerber 文件 + 1 个钻孔文件，文件集合完全一致。
逐行原样对比分类结果（Gerber + 钻孔合计，两侧合计计数）：

```
时间戳行（每次导出都会变）    : 102
%TO.N / G04 TO.N 网络名注释行 : 630   ← 网络名口径迁移的预期差异（GND → /GND）
其它实质差异行                : 0
```

把时间戳与网络名注释归一化后，**所有文件逐行一致**（`归一化后仍不同的文件: 无`）；单独抽取几何/光圈/单位/钻孔指令行比较，
差异同样为 0（`几何/孔径/钻孔指令行不同的文件: 无`）。即：铜层、阻焊、钢网、丝印、外框、钻孔的**图形内容零变化**。

对照由新增工具 `tools/compare_gerber_exports.py` 完成（含 `.gbrjob` 的 JSON 归一化与三类差异分类），
详见 `extracts/gerber_compare_2026-09-15.txt`、`extracts/gerber_rawdiff_2026-09-15.txt`。

### 4.4 DRC / ERC

```
kicad-cli pcb drc --refill-zones --severity-all : violations 0 / unconnected 0 / parity 0
kicad-cli sch erc --severity-all                : 0
```
详见 `extracts/drc_erc_2026-09-15.txt`。

### 4.5 门禁复跑

14 个脚本全部 `exit=0`（含任务要求的 8 个）：

```
verify_export_ready  audit_manufacturing_claims  verify_outline_sync  audit_jlc_dfm_constraints
audit_external_pinmap  audit_j2_orientation  verify_2280_adapter_sync  verify_j2_library_equivalence
audit_reference_continuity  audit_buck_footprint_thermal  audit_high_speed_lengths
audit_j1_dummy_no_copper  audit_documented_bom  verify_schematic_pcb_parity
```
详见 `extracts/gates_2026-09-15.txt`。

> `audit_external_pinmap` 的引脚↔网络断言仍为**规格表与板上网络的逐字相等**，未改为子集/模糊匹配：
> 一致性通过 `kicad_net_names.short_net()`（去掉 KiCad 根图纸前缀）后逐字比较。

---

## 5. 残留与观察

1. **已清零，无残留 parity 项。** 四类计数均为 0。
2. **范围外观察（本次未改，供裁决）**：本板 27 个封装中只有 4 个带 `(attr …)`，SMD 无源器件普遍没有
   `smd` 属性位。KiCad 的 parity/DRC 不检查该位，CPL 导出也不依赖它（导出以「是否排除坐标文件」为准，
   且 `tools/generate_jlc_bom_cpl.py` 另有白名单校验），因此本次未动它。若要彻底规范化，可作为独立事项处理。
3. `PCIe_to_M2-job.gbrjob` 只因 `CreationDate` 而不同（已归一化）。
4. **H3–H7 与本仓自有 gate 的关系（lead 指定复核项）**：H3–H7 仍是无原理图符号的 PCB-only 机械件，
   因此 `tools/verify_schematic_pcb_parity.py` 的 `ALLOWED_PCB_ONLY_REFS = {H3,H4,H5,H6,H7}` **仍然需要保留**，
   它不构成新的 mismatch：该脚本声明的 PCB-only 允许名单与 KiCad 原生 parity 现在把 H3–H7 判为「board_only」是**同一语义的两种表达**。
   若删掉该名单，本仓脚本反而会重新报 5 项仅 PCB 有的封装。
5. **J2 触点计数**：`verify_schematic_pcb_parity` 复跑结果仍为 `J2 M-key contacts=67 (1-58,67-75)`、
   `components=22`、`all schematic pins=178`、`connected schematic pins=141`，与本项动工前逐项相同；
   BOM/CPL 语义未受影响（H3–H7 本就不进 BOM/CPL，本次把该意图显式化为属性位）。

---

## 6. 复现命令

一键复现全部证据（推荐；自动从基线 revision 取只读快照作为「改前」样本）：

```bash
bash docs/reference/schematic_parity_fix/extracts/regenerate_evidence.sh 4861609
```

脚本内部等价于下列步骤：

```bash
# 0) 环境
export PCIE_M2_KICAD_PYTHON=1
export PCIE_M2_KICAD_CLI=$(which kicad-cli)
export PCIE_M2_KICAD_ROOT=/usr/share/kicad
export PCIE_M2_KICAD_SYMBOLS=/usr/share/kicad/symbols

# 0.5) 取基线快照（不改动工作区）
mkdir -p /tmp/p9base && git archive 4861609 | tar -x -C /tmp/p9base

# 1) 修复（dry-run 先看改动清单，幂等）
python3 tools/fix_schematic_parity.py
python3 tools/fix_schematic_parity.py --apply

# 2) parity 四类计数（改前在 /tmp/p9base 内跑、改前/改后各一次）
kicad-cli pcb drc --schematic-parity --severity-all --format json -o /tmp/parity.json PCIe_to_M2.kicad_pcb

# 3) 几何零漂移（改前直接由 git 读取基线 revision）
python3 tools/verify_net_rename_zero_drift.py --before-rev 4861609 --after PCIe_to_M2.kicad_pcb \
  --declare H3.attr --declare H4.attr --declare H5.attr --declare H6.attr --declare H7.attr

# 4) Gerber / 钻孔 对照
( cd /tmp/p9base && kicad-cli pcb export gerbers -o /tmp/gb_before/ PCIe_to_M2.kicad_pcb )
( cd /tmp/p9base && kicad-cli pcb export drill   -o /tmp/dr_before/ PCIe_to_M2.kicad_pcb )
kicad-cli pcb export gerbers -o /tmp/gb_after/ PCIe_to_M2.kicad_pcb
kicad-cli pcb export drill   -o /tmp/dr_after/ PCIe_to_M2.kicad_pcb
python3 tools/compare_gerber_exports.py --before /tmp/gb_before --after /tmp/gb_after \
  --drill-before /tmp/dr_before --drill-after /tmp/dr_after

# 5) DRC / ERC
kicad-cli pcb drc --refill-zones --severity-all --format json -o /tmp/drc.json PCIe_to_M2.kicad_pcb
kicad-cli sch erc --severity-all --format json -o /tmp/erc.json PCIe_to_M2.kicad_sch
```

---

## 7. 边界与措辞声明

* 本次改动全部落在「原理图一致性」范围：网络名口径、封装字段、封装属性位、J1 属性对齐，
  以及为使脚本继续可用而做的网络名口径适配。
* 未改动任何铜箔几何、层叠、线宽线距、过孔、铺铜、封装位置或网络连接（§4.2 已逐项证明）。
* 未使用任何规则降级、检查静默或断言放宽来「消掉」告警；170 项全部按 KiCad 标准做法消除。
* 本次提交不含与本主题无关的工作区改动（工作区中另有其他成员正在编辑的文档，未纳入提交）。
