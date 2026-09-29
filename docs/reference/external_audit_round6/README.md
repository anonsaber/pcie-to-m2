# 第六轮外部审核整改 —— 取证包索引（2026-09-16）

**收件人**：外部独立审核（第六轮）
**对象**：PCIe CEM x4 金手指（host 侧）→ M.2 Key M（device 侧）NVMe 被动转接卡

本目录为第六轮审核整改的自包含证据包。所有验证命令与原始输出内联在各文档内，审核方可在仓库内独立复现（`git show <hash>`、`python3 tools/<gate>`、`kicad-cli ...`），无需访问任何仓库外路径。

**措辞约定**：本目录与 `docs/tracking/OPEN_ITEMS.md` 第六轮各节的记录**不使用「误报 / 放行 / 豁免」等表述**；3 项均为审计提出、lead 独立复算成立的设计/设置项，逐条落实。仍开放的量产性能边界（3A 温升、负载跳变、主机枚举/持续传输）仍需板回来实测，非静态检查可证。

## 文档清单

| 文件 | 内容 | 自包含程度 |
|---|---|---|
| `RESPONSE_ROUND6_2026-09-16.md` | **对外审核答复**（三项 ①②③ 落实 + 独立验证边界 + 仍开放边界） | 自包含，零内部路径 |
| `RESULT_SIXTH_2026-09-16.md` | ①②③ 整改结论、逐项数据、对照实验（attr 存在性 vs 取值、圆点位置） | 引用 `extracts/` |
| `extracts/drc_2026-09-16.txt` | DRC/ERC 原始输出（0 错误 / 0 未连接 / 4 warning） | 自包含 |
| `extracts/r6_drc.json` | DRC JSON 原始 | 自包含 |
| `extracts/audit_body_envelope_r6.txt` | 16 号门禁落盘态输出（含全部 21 器件包络来源） | 自包含 |
| `extracts/body_envelope_2026-09-16.txt` | 16 号门禁整改前基线复跑 FAIL 复现 + 修复后 PASS + 3 项紧邻说明 | 自包含 |
| `extracts/erc_r6.txt` | ERC 原始输出 | 自包含 |
| `extracts/sixth_all_gates_2026-09-16.txt` | 14 门禁全量重跑汇总 | 自包含 |
| `extracts/r6_gerber_compare.txt` | 生产 Gerber 去时间戳逐字节对比 | 自包含 |
| `extracts/r6_bomcpl.log` | BOM/CPL 生成器重跑日志 | 自包含 |

## 整改提交链

| 提交 | 主题 | 对应整改项 |
|---|---|---|
| `a889e10` | Fix L1/CSS1 body-envelope interference | ① |
| `a1b73f4` | 规则翻回 + U1/L1 库 attr smd + BOM 18 行改指本地库 | ②③ |
| `77a5e59` | OPEN_ITEMS 登记补上提交哈希 | 登记（纯文档） |
| `6c849ca` | 第六轮取证包 + 自包含审核答复 + 结论登记 | 收官（纯文档） |

## 独立验证基线（HEAD `77a5e59`，2026-09-16）

- ERC `kicad-cli sch erc --severity-all`：**0 违规**
- DRC `kicad-cli pcb drc --severity-all`：**0 错误 / 0 未连接 / 4 warning**（= H6/H7 插座定位孔 courtyard 机械孔例外，设计已登记，非新增）
- 14 项自动门禁（含新增第 16 号 `audit_body_envelope.py`）：**14/14 exit=0**；补充佐证 `verify_lib_footprint_equivalence` 与 `verify_2280_adapter_sync` 亦 exit=0（合计 16/16，见 RESULT_SIXTH V9）
- 生产 Gerber 去时间戳逐字节对比：铜层/阻焊/钢网/Edge_Cuts/内层/钻孔 —— 仅 `F_Cu`/`F_Mask`/`F_Paste` 在 CSS1 移动处与 `F_Silkscreen`（U1 定位圆点/边线）有差异；其余层与改前逐字节相同。
