# Changelog

本项目变更记录。格式：日期 + 序号 + 标题。

---

## 2026-09-29 - #2 - 文档结构大重组（39 → 12 文件）

### 决策

- **活跃文档压缩至 12 个**：从 39 个活跃文件 + 8 个目录压缩为 12 个文件 + 3 个目录。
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

- **活跃文档**：12 个（README、CHANGELOG、DOC_CLASSIFICATION、AUDIT_HISTORY、REFERENCE_MATRIX、REFERENCE_CONNECTOR、REFERENCE_SCHEMATIC、DESIGN、BOM、PRODUCTION、JLC_ORDER_CHECKLIST、OPEN_ITEMS）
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
