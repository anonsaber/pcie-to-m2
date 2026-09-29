# external_audit_round7 / extracts — 证据提取说明

本目录是第七轮外部独立审计（2026-09-17）复算核验与三项整改（R7-①②③）的**原始证据包**，一经落盘不改写。所有文件由 2026-09-17 在项目根目录复跑工具链生成，与 `RESULT_SEVENTH_2026-09-17.md` 各结论一一对应。

| 文件 | 内容 | 对应结论 |
|---|---|---|
| `erc_r7.txt` | ERC（`--severity-all`）全量输出 | 电气一致性 0 error / 0 warning |
| `drc_r7.txt` | DRC（`--severity-all --format json`）统计 | 4 warning = H6/H7 定位孔既有基线，0 error，`courtyards_overlap` 已不出现 |
| `all_gates_r7.txt` | 15 道 AUDITS 门禁全量复跑逐条 exit | 15/15 PASS（含新增第 15 道 BOM/CPL 漂移自检） |
| `audit_body_envelope_r7.txt` | 第 16 道门禁 `audit_body_envelope.py`（L1↔CSS1 包络净距） | PASS，0 本体重叠，3 条最紧净距复核项 |
| `courtyard_before_after_r7.txt` | R7-① 三个位号（CSS1/L1/U1）`F.CrtYd` 改前/改后 + 库↔板逐坐标一致 + 全量两两重叠统计 | 0 重叠，2 组合法相切（CSS1↔U1、U1↔CBOOT1） |
| `gerber_zero_drift_r7.txt` | 生产 13 层 Gerber 改前/改后逐字节比对（去头部元数据） | 13/13 SAME = 几何零漂移（仅 F.Courtyard 层坐标变，不在生产层集） |
| `cpl_bom_reconciliation_r7.txt` | 审计目标 PCB SHA-256 对账 + 受控交付物 BOM 名 + gitignore 快照 + 漂移自检输出 | CPL 指控根因（gitignored 快照）与 F3（BOM 名已合规）双验证 |

## 复现命令（与项目既有约定一致）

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
for s in <15 道 AUDITS 逐脚本>; do python3 tools/$s; done
```

> 与 round4/round6 惯例一致：证据文件一经落盘不改写；如需更新请生成新文件（如 `_v2`），并在主文件注明引用。
