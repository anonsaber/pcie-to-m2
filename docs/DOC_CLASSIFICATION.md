# 文档分类清单

本文件列出仓库所有文档及其分类状态。

**状态说明**：
- ✅ **活跃**：当前有效，需要维护
- 📦 **归档**：历史参考，不活跃维护
- 🔁 **待合并**：内容已并入其他文档，可归档
- 🗑️ **待删除**：确认后删除

---

## 活跃文档（21 个）

### 核心设计
- ✅ `docs/README.md` - 项目索引
- ✅ `docs/REFERENCE_MATRIX.md` - 参考矩阵
- ✅ `docs/design/DESIGN.md` - 主设计文档
- ✅ `docs/design/LAYOUT.md` - 布局规范
- ✅ `docs/design/EDA_INTEROPERABILITY_RULES.md` - EDA 规则
- ✅ `docs/design/REFERENCE_PLANE_CONTINUITY_EVALUATION.md` - 参考平面评估

### 生产/下单
- ✅ `docs/production/BOM.md` - 物料清单
- ✅ `docs/production/PRODUCTION.md` - 生产指南
- ✅ `docs/production/JLC_ORDER_CHECKLIST.md` - 下单检查清单
- ✅ `docs/production/BOM_CROSSCHECK.md` - BOM 交叉检查
- ✅ `docs/production/ASSEMBLY_ROUTES.md` - 装配路线
- ✅ `docs/production/HAND_ASSEMBLY_MANUAL.md` - 手工装配手册
- ✅ `docs/production/EXPORT_GUIDELINES.md` - 导出指南
- ✅ `docs/production/IMPEDANCE_REQUIREMENTS.md` - 阻抗要求
- ✅ `docs/production/J1_BEVEL_REQUIREMENTS.md` - J1 斜边要求
- ✅ `docs/production/JLC_DFM_CONSTRAINTS.md` - JLC DFM 约束
- ✅ `docs/production/JLC_CN_EVIDENCE.md` - JLC 中文证据
- ✅ `docs/production/EASYEDA_DRC_GOLDFINGER_EVIDENCE.md` - EDA DRC 证据
- ✅ `docs/production/GOLDFINGER_DRC_VS_DFM_EVIDENCE.md` - DRC vs DFM 证据
- ✅ `docs/production/POWER_VALIDATION.md` - 电源验证

### 追踪/决策
- ✅ `docs/tracking/OPEN_ITEMS.md` - 开放项
- ✅ `docs/tracking/REJECTED_OPTIONS.md` - 拒绝选项
- ✅ `docs/tracking/SCHEMATIC_PARITY_REVIEW.md` - 原理图一致性审查

### 机械/计划
- ✅ `docs/mechanical/M2_2260_TO_2280_ADAPTER.md` - 2260→2280 适配
- ✅ `docs/plan/R9_j2_dual_feed_plan_2026-09-28.md` - R9 双馈入方案（已完成，保留作为历史参考）
- ✅ `docs/verification/ELECTRICAL_SIMULATION_2026-09-03.md` - 电气仿真

### 新文档
- ✅ `docs/CHANGELOG.md` - 变更记录（新增）
- ✅ `docs/DOC_CLASSIFICATION.md` - 本文件（新增）

---

## 已归档文档（6 个）

### 废弃路线
- 📦 `docs/archive/README.md` - 归档索引
- 📦 `docs/archive/abandoned_routes/README.md` - 废弃路线索引
- 📦 `docs/archive/abandoned_routes/jlc_1080_cam/JLC_ONLINE_CAM_2026-08-25.md`
- 📦 `docs/archive/abandoned_routes/jlc_1080_cam/JLC_ONLINE_CAM_2026-08-28.md`
- 📦 `docs/archive/abandoned_routes/jlc_1080_cam/JLC_ONLINE_CAM_2026-08-30.md`
- 📦 `docs/archive/abandoned_routes/mechanical_trim/EDGE_CUT_TRIM_PLAYBOOK.md`
- 📦 `docs/archive/declined_optimizations/README.md`
- 📦 `docs/archive/declined_optimizations/SW_NODE_AND_RPEDET1_DECLINED_2026-09-15.md`

---

## 待合并文档（27 个）

### 外部审计（5 轮，27 个文件）
这些文档记录了多轮外部审计的过程，内容大量重叠。建议合并为 `AUDIT_HISTORY.md` 后归档。

- 🔁 `docs/reference/external_audit_round4/README.md`
- 🔁 `docs/reference/external_audit_round4/EXTERNAL_AUDIT_RETROSPECTIVE_2026-09-16.md`
- 🔁 `docs/reference/external_audit_round4/CHECKSUMS_datasheets_2026-09-16.md`
- 🔁 `docs/reference/external_audit_round4/PLAN_A_courtyard_2026-09-15.md`
- 🔁 `docs/reference/external_audit_round4/PLAN_B_library_refs_2026-09-15.md`
- 🔁 `docs/reference/external_audit_round4/PLAN_C_clkreq_note_2026-09-15.md`
- 🔁 `docs/reference/external_audit_round4/RESPONSE_RPEDET1_2026-09-15.md`
- 🔁 `docs/reference/external_audit_round4/RESULT_A_courtyard_2026-09-15.md`
- 🔁 `docs/reference/external_audit_round4/RESULT_C_clkreq_note_2026-09-15.md`
- 🔁 `docs/reference/external_audit_round4/extracts/review_38187e7_2026-09-16.md`
- 🔁 `docs/reference/external_audit_round5/README.md`
- 🔁 `docs/reference/external_audit_round5/RESPONSE_ROUND5_2026-09-16.md`
- 🔁 `docs/reference/external_audit_round5/RESULT_SECOND_THIRD_2026-09-16.md`
- 🔁 `docs/reference/external_audit_round5/RESULT_SMD_ATTR_2026-09-16.md`
- 🔁 `docs/reference/external_audit_round6/README.md`
- 🔁 `docs/reference/external_audit_round6/RESPONSE_ROUND6_2026-09-16.md`
- 🔁 `docs/reference/external_audit_round6/RESULT_SIXTH_2026-09-16.md`
- 🔁 `docs/reference/external_audit_round7/README.md`
- 🔁 `docs/reference/external_audit_round7/RESPONSE_ROUND7_2026-09-17.md`
- 🔁 `docs/reference/external_audit_round7/RESULT_SEVENTH_2026-09-17.md`
- 🔁 `docs/reference/external_audit_round7/extracts/README.md`
- 🔁 `docs/reference/external_audit_round9/README.md`
- 🔁 `docs/reference/external_audit_round9/RESPONSE_JLC_EIGHTH_NINTH_ROUND_2026-09-22.md`
- 🔁 `docs/reference/external_audit_round9/extracts/R9_second_feed_feasibility_2026-09-28.md`
- 🔁 `docs/reference/external_audit_round9/umax_contact_current_inquiry_2026-09-28.md`

### 取证文档（10 个文件）
这些文档记录了特定问题的取证过程，结论已并入活跃文档。

- 🔁 `docs/reference/README.md` - 参考索引
- 🔁 `docs/reference/h3_2260_mount_forensics/README.md`
- 🔁 `docs/reference/independent_review_response/REPORT_TO_FIX_STATUS.md`
- 🔁 `docs/reference/m2_j2_land_pattern/J2_end_fix_pad_orientation_recheck_2026-09-14.md`
- 🔁 `docs/reference/m2_j2_land_pattern/J2_end_pad_land_pattern_check.md`
- 🔁 `docs/reference/m2_j2_land_pattern/J2_library_pad_angle_fix_2026-09-15.md`
- 🔁 `docs/reference/m2_j2_land_pattern/J2_library_scan_2026-09-15.md`
- 🔁 `docs/reference/m2_j2_land_pattern/umax_vector_landpattern_request.md`
- 🔁 `docs/reference/m2_pin69_pedet/PEDET_forensics_report.md`
- 🔁 `docs/reference/schematic_parity_fix/SCHEMATIC_PARITY_FIX_2026-09-15.md`

---

## 待删除文档（0 个）

确认后添加。

---

## 下一步

1. ✅ 创建 `CHANGELOG.md`
2. ✅ 创建 `DOC_CLASSIFICATION.md`（本文件）
3. ⏳ 创建 `AUDIT_HISTORY.md` - 合并 5 轮审计为单文件
4. ⏳ 用户确认后，归档「待合并」文档
5. ⏳ 更新 `docs/README.md` 索引
