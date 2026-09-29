# external_audit_round9 — 第八轮（2026-09-22）与第九轮（2026-09-28）外部独立审计自包含证据包

> 对应 `docs/tracking/OPEN_ITEMS.md` 的「第八轮外部独立审计（2026-09-22）」与「第九轮外部独立审计（2026-09-28）」章节。两轮同批答复，故合并为一个目录。
> 本目录为**自包含、零内部路径**证据包：结论均可由同目录 `extracts/` 的原始输出独立复核，不假设审计方持有本仓库内部文件。

## 目录结构

- `RESPONSE_JLC_EIGHTH_NINTH_ROUND_2026-09-22.md` — 自包含答复（面向审计方，零内部路径，用词合规：不使用「误报」「放行」「豁免」，采用「厂商声明值」「尚未通过实物验证」）。
- `umax_contact_current_inquiry_2026-09-28.md` — 向 UMAXCONN 索取接触电阻与单针额定电流的**邮件草稿（未发出，是否发出由项目负责人决定）**，含决策树。
- `README.md` — 本索引。
- `extracts/` — 原始证据（0.5 A 第三方浏览器复核 / 额定分档 sweep / J2 焊盘与 3.3 V 拓扑测量 / 节点法电流模型 / 整改方案对比），一经落盘不改写。
- `screenshots/` — LCSC C601195 规格截图。

## 两轮共 5 项指控的裁定（速查）

| 轮次 | 项 | 裁定 | 处置 |
|---|---|---|---|
| 8 | 声明 04「余量充足」证据不足（**唯一阻断项**） | 成立——证据不足是措辞问题，非设计缺陷 | 路径 A：收紧措辞 + 首板 2 项实测（端子 ≥3.135 V 且纹波 <50 mV pk-pk；U1/L1 壳温 ≤60 °C） |
| 9 | J2 单针电流超额定 | **真实设计余量问题**，非措辞问题 | **已整改（commit `3e5088f`，In1.Cu 1.6 mm 双馈入）**：峰值单针 116.1% → **91.2%**。残余风险转为触点电阻测量项，见 `docs/production/JLC_ORDER_CHECKLIST.md` §8.3.1 |
| 9 | L1 电感应力 | 已记录为已知接受风险 | 未实施（换 1812 / 维持 1210 / 降低负载 三选项） |
| 9 | courtyard 基线 warning | 属早先 courtyard 口径决策产物，非新缺陷 | 未实施（无需改动） |
| — | 两轮共同 | 审计方**均未读 `docs/`、未用 Git 历史或差异**；两轮均未签署完整打样 | 我方以独立复算纠正其性质与严重性 |

## 关键结论

1. **0.5 A/触点的来源与归属**：官网产品页字段「端子额定电流 (A max) = 0.5」，经 4 个独立通道确认。后端 JSON 中该字段为 `RatedCurrent`，位于**整件产品对象**、不在端子/针脚层级；按端子类别分类的 `TerminalRated` 字段在 **M.2 NGFF 类目 75 个料号逐行取回（75/75 全覆盖）中全部为空**（空 75 / 非空 0）→ 对该类目是**完整枚举证明，非抽样**。→ **只能表述为「厂商声明值，未经独立测试验证」**。
2. **无 ≥1.0 A 机械互换替代品**：M.2 NGFF 类目额定分档 0.5 A → 72 款、1.0 A → 3 款（`M.25055-1A-RDM` / `-RCM` / `-R2M`，5.5 mm 高封装，与本项目 **4.2 mm 高** 不兼容）；0.75/1.1/1.5/3/6/9 A →「暂无记录」。72+3=75，穷尽整个类目，无混档。类目内 `ProductLine` 分布 `91302`→69 / `M.24053`→3 / `M.25055`→3 —— 即 1.0 A 档是**另一个产品型而非 91302 变体**，91302 型 69 款**全为 0.5 A**。
3. **触点电阻是唯一决定性变量**：节点法（逐节点压降，非并联通路）下 V0 单点拓扑触点电阻 0 mΩ → 峰值单针 1.0208 A、30 mΩ → 0.5804 A、50 mΩ → **0.5094 A**；0.5 A 交叉点在触点电阻 53.952 mΩ。单针分布极差 40.7 倍。
   - **R9-① 已整改（commit `3e5088f`，In1.Cu 1.6 mm 双馈入）**：同几何下峰值单针降至 **0.4561 A（91.2%）**，0.5 A 交叉点由 53.952 mΩ 收紧至 **18.32 mΩ**。同厂实测区间 30–120 mΩ 全部落在达标侧（0.4561 → 0.3741 A）。
   - **「物理极限」结论的适用范围**：最优馈入阻抗（R=1.895 mΩ）下 9 针 3.0 A 峰值单针仍 **0.4974 A（99.5%）**——但**这只在触点电阻 r_c = 0 mΩ 的边界条件下成立**。该值已由 `tools/trace_ceiling_check.py` 独立复算确认（r_c=0 的铜界 0.4974 A 与馈入挂接点无关；r_c=30 mΩ 的铜界 0.3598 A）。因此**不可笼统表述为「3 A 就是物理极限」**——正确表述是「r_c < 18.32 mΩ 时布线无法自救，达标与否由触点电阻决定」。
   - **勘误 2026-09-28**：原 50 mΩ 值 0.4485 A、20 mΩ 值 0.7137 A、40 mΩ 值 0.5024 A 均无法由仓库任一已提交模型复现，脚本复算值分别为 **0.5094 / 0.6433 / 0.5389 A**，已作废；详见 `docs/tracking/OPEN_ITEMS.md` 第九轮条目勘误段。

4. **触点电阻是唯一能一次塌缩不确定性的数**，厂商未公布。（**决策树已随 R9-① 改版作废重排**：原「≥40 mΩ 无需改板；25–40 mΩ 配合网卡功耗 ≤2.5 A；<25 mΩ 改版重布」基于错误的 40 mΩ 行数据。整改后交叉点 18.32 mΩ，新判定：≥18.32 mΩ 达标、<18.32 mΩ 回退失败处置。见 `docs/tracking/OPEN_ITEMS.md` 第九轮条目。）

## 我方未主张完整打样签署

第九轮 R9-① 为真实设计余量问题，**已于同日落地整改（commit `3e5088f`，In1.Cu 端侧第二馈入，r_c=30 mΩ 下单针峰值 0.5804 A → 0.4561 A、超标针 3 → 0）**，故本轮结论已从「不主张签署完整打样」改为「可进入验证性打样，§8.3 + §8.3.1 判据硬不通过」。首板必测项已落盘 `docs/production/JLC_ORDER_CHECKLIST.md` §8（含 §8.3 J2 单针电流与触点温升、§8.3.1 整改结果与残余风险，状态标为「尚未通过实物验证」）。

## 复现命令

```bash
export PCIE_M2_KICAD_PYTHON=1
export PCIE_M2_KICAD_CLI=/usr/bin/kicad-cli
export PCIE_M2_KICAD_ROOT=/usr/share/kicad
export PCIE_M2_KICAD_SYMBOLS=/usr/share/kicad/symbols
cd <项目根>
# 电流模型（节点法）与整改方案对比
python3 docs/reference/external_audit_round9/extracts/model_j2_per_pin_current.py
python3 docs/reference/external_audit_round9/extracts/compare_remediation_variants.py
# 几何测量
python3 docs/reference/external_audit_round9/extracts/measure_j2_power_pins.py
python3 docs/reference/external_audit_round9/extracts/measure_3v3_topology.py
# 文档门禁
python3 tools/audit_document_drift.py
python3 tools/audit_manufacturing_claims.py
```
