# external_audit_round7 — 第七轮外部独立审计（2026-09-17）自包含证据包

> 对应 `docs/tracking/OPEN_ITEMS.md` 的「第七轮外部独立审计（2026-09-17）」章节。本目录为**自包含、零内部路径**证据包：所有结论均可由同目录 `extracts/` 的原始输出独立复核，不假设审计方持有本仓库内部文件。

## 目录结构
- `RESPONSE_ROUND7_2026-09-17.md` — 自包含答复（面向审计方，零内部路径，用词合规）。
- `RESULT_SEVENTH_2026-09-17.md` — 复算核验结论 + 三项整改（R7-①②③）落盘 + 提交链。
- `README.md` — 本索引。
- `extracts/` — 原始证据（ERC/DRC/15 道门禁/第 16 道门禁/courtyard 前后对比/Gerber 零漂移/CPL-BOM 对账），一经落盘不改写。

## 审计方 3 项指控的裁定（速查）
| 指控 | 裁定 | 处置 |
|---|---|---|
| F1 CPL 坐标漂移 | 成立的**对象是 gitignored 可再生缓存**，非受控交付物；取证时刻快照确实旧 | 09-17 03:37 已刷新；R7-② 新增第 15 道漂移自检杜绝再犯 |
| F2 L1↔CSS1 包络/courtyard | 真实设计文件缺陷（courtyard 未并入焊盘外包） | R7-① 修回「本体∪焊盘外包+margin」，`courtyards_overlap`=0 |
| F3 18 器件 BOM 名 | 受控交付物已合规（18/18 全 Production 名），仅缓存同源 | 无设计改动，随 F1 澄清 |

## 可进入小批验证性打样判定（独立复现）
15/15 AUDITS + 第 16 道 PASS、ERC 0/0、DRC 4w/0e（H6/H7 基线）、13 层生产 Gerber 几何零漂移 → **与审计方「可进入小批验证性打样」一致**。

## 复现命令
```bash
export PCIE_M2_KICAD_PYTHON=1
export PCIE_M2_KICAD_CLI=/usr/bin/kicad-cli
export PCIE_M2_KICAD_ROOT=/usr/share/kicad
export PCIE_M2_KICAD_SYMBOLS=/usr/share/kicad/symbols
cd <项目根>
kicad-cli sch erc --severity-all PCIe_to_M2.kicad_sch
kicad-cli pcb drc --severity-all --format json --output /tmp/r7_drc.json PCIe_to_M2.kicad_pcb
python3 tools/audit_body_envelope.py
python3 tools/audit_bom_cpl_drift.py
```
（15 道 AUDITS 逐脚本见 `extracts/all_gates_r7.txt`。）
