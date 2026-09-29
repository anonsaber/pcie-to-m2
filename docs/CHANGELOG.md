# Changelog

本项目变更记录。格式：日期 + 序号 + 标题。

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
