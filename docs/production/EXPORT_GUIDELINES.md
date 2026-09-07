# 导出规范：KiCad → 立创EDA专业版（.epro）

> 适用范围：本仓库（PCIe x4 → M.2 M-Key）向外部同事交付 `.epro` 工程包前的检查、导出、验证全流程。
> 本文件与 `verify_export_ready.py`（tools/）配套使用。导出前必须通过该校验脚本。

## 1. 导入事故记录（J1 封装丢失，报告内部编号 `$1I2`）

### 1.1 现象

交付给同事的 `.epro`（立创EDA专业版）工程中，**J1 封装丢失**：原理图符号还在，但 PCB 上 J1 无实体封装，无法布局布线；当次导入报告使用内部编号 `$1I2` 指向该对象。

`$1I2` 是立创EDA专业版网表的 `Channel ID`，不是 KiCad 位号，也不永久代表 J1。分析其它导入包时，必须在对应 `.enet/.epro` 中由同一对象的 `Designator` 反查真实位号，禁止仅凭 `$1I2` 猜测元件。

### 1.2 根因

本地原理图 J1 的 `Footprint` 属性仍指向 KiCad 标准库：

```
Connector_PCBEdge:BUS_PCIexpress_x4        ← 原理图属性（KiCad 标准库）
```

而 PCB 实际使用的是项目本地自定义库：

```
Production:PCIe_x8_mech_x4_active_edge_candidate   ← PCB 实际封装（libraries/Production.pretty/）
```

导出/转换工具按**原理图 `Footprint` 属性**解析封装。KiCad 标准库引用在本地可用，但在立创EDA专业版环境中解析失败 → J1 封装被丢弃。U1/J2/L1 等指向 `Production:` / `Custom:` 项目库的元件均正常，进一步证明根因是"非项目库引用"而非转换器整体故障。

### 1.2.1 J1 封装语义（务必理解，禁止替代）

`Production:PCIe_x8_mech_x4_active_edge_candidate` 的真实定义：

- **x8 豁口外形**：机械板边豁口按 x8 长度做（外形是 x8 形状）。
- **x4 active**：前 x4 位置有铜（电气触点，连接 PCIe x4 信号）。
- **x4 dummy**：后 x4 位置**无铜、无金属**（纯机械对齐，让板子能插进 x8 槽位）；该区由 `audit_j1_dummy_no_copper.py` 审计（dummy 区 x 84.15~99.30mm 禁止任何铜，通过 `J1_DUMMY_ALL_COPPER_KEEPOUT` 与 `J1_BEVEL_INNER_COPPER_KEEPOUT` 区强制）。
- 标准 KiCad 库 `Connector_PCBEdge:BUS_PCIexpress_x4` 只是焊盘的"来源"（封装 descr 原文：pads copied from KiCad Connector_PCBEdge:BUS_PCIexpress_x4），**不是等效替代**。

因此，本事故不是"丢了一个封装属性"那么简单，而是：

1. **若导出后 J1 被标准 x4 封装替代 → 机械外形错误**（x4 长度，无法插入 x8 槽位），是**机械级别**的错误；**被纯标准 x8（BUS_PCIexpress_x8）替代同样违规**（dummy 区会生铜）。
2. **dummy 区无铜是设计硬要求**：任何替代封装都**不允许在 dummy 区产生铜**（违反会破坏 x8 机械对齐与电气隔离）；替代/修复后必须重跑 `audit_j1_dummy_no_copper.py` 通过。active x4 焊盘几何源自标准 x4 是设计本意、允许。
3. **原理图 `Footprint` 属性（`Connector_PCBEdge:BUS_PCIexpress_x4`）只是历史遗留引用**，与 PCB 实际封装语义不同，**不能作为导出依据**。

### 1.3 教训

1. **原理图封装属性 ≠ PCB 实际封装**是此类事故的源头。原理图 `Footprint` 字段是导出转换的唯一封装依据，必须与 PCB 最终使用的封装一致。
2. **指向 KiCad 标准库的引用是导出风险项**：本地可解析 ≠ 目标环境可解析。J1 等定制/关键封装必须落在随包分发的项目库内；阻容和 LED 的常用标准库引用已有一次实际导入成功证据，当前作为警告保留，但每个新导入包仍须核对，不得把这次通过外推为所有标准库都可靠。
3. **J1 这类带机械约束的自定义封装不可被标准件替代**：丢失/替代是机械级错误（无法插入目标槽位），且替代品可能在 dummy 区产生铜违反设计要求。
4. 依赖"肉眼检查"不可靠：22+ 元件逐一核对成本高且易漏，必须用脚本自动校验（见 §2）。

## 2. 导出前检查清单

### 2.1 自动检查（必须全过）

```bash
python3 tools/verify_export_ready.py
```

脚本输出 PASS 或 FAIL，FAIL 时退出码非零。检查项：

| 检查项 | 说明 |
| --- | --- |
| 原理图 vs PCB 封装一致性 | 逐位号对比，任何不一致（如 J1 案例）即 FAIL |
| 库注册与文件存在 | `fp-lib-table` 注册的库必须存在，且 `libraries/<lib>.pretty/<name>.kicad_mod` 文件存在 |
| 导出风险项 | 冷门或关键的非项目库引用为 FAIL；已有实际导入成功证据的常用 `Resistor_SMD:`、`Capacitor_SMD:`、`LED_SMD:` 引用列为 WARNING，并要求在新导入包中复核 |
| 位号存在性 | 原理图有而 PCB 无（或反之）的位号列出（注意 H3/H4/H5 等仅机械安装孔可能合理，需人工确认） |

**处理原则：**
- 封装不一致（如 J1）：在原理图中把 `Footprint` 属性改为与 PCB 一致的 `Production:PCIe_x8_mech_x4_active_edge_candidate`（或反向，以 PCB 最终实物为准），然后重跑脚本至 PASS。**J1 严禁用标准 x4 或标准 x8 封装替代**：J1 = x8-mech 自定义封装；x4 active 焊盘几何源自标准 x4（允许）；dummy 区必须无铜无金属；禁止整体替换为纯标准 x4（丢 x8 机械外形）或纯标准 x8（dummy 区会生铜）。替代是机械级错误且可能在 dummy 区产生铜，违反 `audit_j1_dummy_no_copper.py` 审计。修复后须重跑 `audit_j1_dummy_no_copper.py` 确认 dummy 区仍无铜。
- 标准库引用（无源阻容 LED 等）：脚本列为 WARNING 的常用库可以保留，但导入后必须抽检并以 BOM/CPL 交叉核对；未列入已验证集合的标准库仍为 FAIL，需迁入项目库或取得该次导入证据后再放行。
- 脚本为只读校验，不修改任何设计文件；修复动作在 KiCad GUI 中手动完成。

### 2.2 人工确认项

- [ ] BOM 已生成且位号/数量与原理图一致（`docs/production/BOM.md` 或导出 BOM 文件）。
- [ ] CPL（贴片坐标文件）已生成，坐标与 PCB 布局一致。
- [ ] 设计文档已更新：本仓库 `docs/production/` 下 PRODUCTION / JLC_DFM_CONSTRAINTS / JLC_ONLINE_CAM 等与本次交付版本一致。
- [ ] 原理图 ERC 无未处理错误；PCB DRC 无未处理违规。
- [ ] 自定义库文件（`libraries/`）与原理图/PCB 引用完全同步（如 J1 用 `Production:PCIe_x8_mech_x4_active_edge_candidate`）。
- [ ] J1 禁止整体替换：纯标准 x4（丢 x8 机械外形）❌；纯标准 x8（dummy 区生铜）❌；仅允许 x8-mech 自定义封装 ✅

## 3. 导入立创 EDA 的正确步骤

1. 在 KiCad 中打开工程（`.kicad_pro`），确认原理图、PCB 和项目库均能加载。
2. 运行 §2 全部检查项。
3. 在仓库根目录运行 `python3 tools/package_lceda_import.py` 生成导入包。该脚本先执行导出就绪检查，再只打包 KiCad 工程、原理图、PCB、`fp-lib-table` 和表内注册的项目封装库，并校验 ZIP 文件清单和 CRC。也可以使用 **KiCad 自带的项目归档/压缩功能**生成等价归档；禁止把整个仓库目录直接压缩后当作立创导入包。
4. 在立创 EDA 专业版开始页选择“导入 KiCad”，或先用官方“格式转换助手”转换，再导入转换结果。KiCad 没有“导出立创 EDA 专业版”的内置菜单；`.epro` 是立创侧导入/保存后的产物。
5. 当前正式源文件由 KiCad 10 保存，而立创公开导入页面列出的直接支持版本仍是 KiCad 5.1/5.9。因此导入结果只能视为**待验证转换件**，不能因为导入成功就继承 KiCad 源工程的 PASS；必须完成 §4 和 §5 的封装、网络、铺铜与 BOM/CPL 复核。
6. 仓库 `docs/`、`tools/`、证据和数据手册通过 Git 提交或单独的审核包交付，不混进给 EDA 解析器的 KiCad 导入包。对导入包和审核包分别记录 SHA-256，避免两者用途混淆。

## 4. KiCad → 立创EDA专业版导入注意事项

1. **自定义库必须随 KiCad 项目归档分发**：立创EDA专业版无法访问本机 KiCad 库路径；`Production:` / `Custom:` 的 `.kicad_mod` 必须由 KiCad 项目归档带入，导入后再确认关联结果。
2. **导入后检查自定义封装是否存在**：重点检查 J1、U1、J2、L1（项目自定义库元件）。方法：在立创EDA专业版中打开导入工程的 PCB，搜索位号 J1，确认存在实体封装且外形/焊盘正确。
3. **标准库引用元件**：导入后逐类抽检阻容（如 R1/C1 类）、LED、连接器是否有封装；若转换器对标准库做内置映射则正常，否则按 §2.1 处理。
4. **不要依赖转换器的"自动修复"**：宁可导出前 FAIL 修复，不要导入后人工补救；修复动作需回到 KiCad 源文件完成，保证源工程是唯一事实源。
5. 转换器对 KiCad 属性的支持有限（如文字方向、隐藏属性）：导入后对比位号/值/关键属性是否保留。

### 4.1 已知问题：导入后内层铺铜与 keepout 重叠（间距错误 ×3）

#### 4.1.1 现象

把 KiCad 工程源文件 zip（§3 打包方式）导入立创EDA专业版后，DFM 检查报 **3 个间距错误**：铺铜区域 **e2/e2/e3** 与 禁止区域 **e4/e4/e5** 两两重叠，全部位于 **In1.Cu（内层 1）** 与 **In2.Cu（内层 2）**。

#### 4.1.2 根因（已确认，不是设计错误）

1. **源设计 DRC 为 0**：本机 `kicad-cli pcb drc` 实测 0 violations，KiCad 侧无违规。
2. **In1/In2 是整板 GND 铺铜**，轮廓约 `-0.5..110.5 × -0.5..38.5` mm；两个 keepout 声明了 `copperpour not_allowed`：
   - `J1_DUMMY_ALL_COPPER_KEEPOUT`：(84.1, 25.9) – (99.35, 38.1)
   - `J1_BEVEL_INNER_COPPER_KEEPOUT`：(47.9, 36.4) – (99.35, 38.1)
3. keepout 区域本来就被整板铺铜轮廓盖住。KiCad 里不冲突，是因为**填充器在灌铜时才把 keepout 挖掉**——这个"避开"是动态计算、不写死在文件里。
4. 跨工具导入带走的是**静态铜皮轮廓 + keepout 轮廓**，丢失了"灌铜避让"语义，于是目标软件看到"铜皮盖在 keepout 上"→ 3 个重叠。
5. 外层 F/B 铺铜轮廓收在板内（约 `47.8..82.3 × 27..38.2` mm）未伸入 keepout，故只有内层报错。

#### 4.1.3 结论与处理建议

- 这是**导入后铺铜未按 keepout 重算避让**所致，本质是填充期动态行为在跨工具导入时丢失；**与"重新铺铜"无关**——正确地在目标软件里重新灌铜（识别 keepout 后自动避开）正是修复手段。
- DFM 层**无法用规则规避**（keepout 几何上被整板铜盖住是设计使然），只能二选一：
  1. **导入后在内层重新灌铜**：在立创EDA专业版中对 In1/In2 铺铜重新填充，使其识别 keepout 并自动避让，然后重跑 DFM 确认；
  2. **直接用 Gerber 制造包下单**：不经过导入（Gerber 中铺铜避让已由 KiCad 填充器写死，无此问题）。
- 该问题不影响设计正确性，属跨工具语义丢失；如仍走导入路线，按上述手段处理后应重新跑 DFM 确认。

### 4.2 已知问题：导入器属性串值（值/名称/料号错位）

#### 4.2.1 现象

导入后在"确认导入信息"对话框中，**CBOOT1、CCOMP1** 两个 0603 电容（同符号 `Device:C`、同封装）出现属性串值：

| 位号 | 字段 | 导入前（错） | 导入后（对） |
| --- | --- | --- | --- |
| CBOOT1 | 名称 | 100nF 50V | Device_C |
| CBOOT1 | 网络 1/2 | - / - | BS / SW |
| CCOMP1 | 值 | 100nF 50V | 3.3nF 50V |
| CCOMP1 | 名称 | 3.3nF 50V | Device_C |
| CCOMP1 | 嘉立创料号 | C282519 | C1613 |
| CCOMP1 | 网络 1/2 | - / - | COMP_RC / GND |

可见三类错位：① KiCad 的 **Value 被塞进立创的"名称"列**；② CCOMP1 的"值"和"嘉立创料号"**串成了 CBOOT1 的**（100nF / C282519）；③ PCB 网络显示为「-」（导入器丢失 pad 网络标签）。

#### 4.2.2 根因（已确认，不是设计错误）

1. **源文件四源审计通过**：原理图属性、PCB footprint 属性、`BOM.md`、`tools/generate_jlc_bom_cpl.py` PARTS 表交叉比对，22 个装配位号全部一致，0 串值（详见 `docs/production/BOM_CROSSCHECK.md`）。原理图 netlist 与 PCB pad 网络逐节点精确匹配。
2. **立创导入器字段映射 bug**：把 KiCad 符号的 Value 属性映射到了立创的"名称"字段（应为 Device_C 库符号名）；对同符号同封装元件，属性张冠李戴；PCB pad 网络标签未正确映射（显示「-」）。
3. 与 §4.1 同属跨工具导入语义丢失，不是源设计缺陷。

#### 4.2.3 结论与处理建议

- **点「应用修改」**（保持勾选「同时更新导线的网络」）是**正确且必要**的修复——它把串值/错位恢复成源设计状态（值=3.3nF/100nF、名称=Device_C、料号=C1613/C282519、网络=COMP_RC/GND 与 BS/SW），与 KiCad 源文件逐字段一致。
- **CCOMP1 的 3.3nF 不是误改**：它是 RT8296A 数据手册的 3.3V 补偿值，BOM.md §5.5、REFERENCES.md、JLC_CN_EVIDENCE.md 均确认；C1613 国内目录已核验。
- 应用后跑一次立创 DRC，确认网表错误消失、无新增间距问题。
- **同符号同封装元件可能静默串值**：应用修改后用 `docs/production/BOM_CROSSCHECK.md` 全板核对值/料号（尤其 0603 电容群 CBOOT1/CSS1/CCOMP1/C_M2_3/C_M2_4、0805 电容 CIN/COUT/C_M2_1/2、0603 电阻群），防止串值未被对话框捕获。

## 5. 收件人验证步骤

交付后请收件人（或我方远程确认）执行：

1. 解压 zip，确认目录结构与 §3 一致。
2. 用立创EDA专业版打开 `.epro`，进入 PCB 编辑器。
3. 全板搜索以下位号，逐一确认有封装实体：**J1、J2、U1、L1**（自定义库件），以及任意 2~3 个阻容（C1 类、R1 类）。
4. **J1 专项验证**（x8-mech/x4-active+x4-dummy 自定义封装，禁止用标准 x4 或标准 x8 替代）：确认 J1 封装板边豁口为 **x8 长度**（能对准 x8 槽位）；前 x4 位有铜触点；**后 x4 dummy 位无任何铜**；焊盘映射与原理图 J1 符号一致。任一不符即拒收该包（dummy 区有铜属设计违规，机械外形 x4 属无法使用）。
5. 若任一封装缺失：停止使用该包，回报缺件位号，回到 §2.1 修复后重新导出。

## 6. 常用命令

```bash
# 校验导出就绪
python3 tools/verify_export_ready.py

# 生成并自动校验立创 EDA 导入包；输出位于被 Git 忽略的 outputs/lceda/。
python3 tools/package_lceda_import.py
```

---
*本文档与 `tools/verify_export_ready.py` 配套维护；每次导出前至少执行一次自动校验。*
