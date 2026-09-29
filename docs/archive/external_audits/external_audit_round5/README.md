# 第五轮外部独立审计（2026-09-16）

**审计方式**：外部独立审计仅读取全部 announce 声明，未读 docs、未用 Git 历史、未改工程。
**结论**：可进入小批验证性打样（用已核对完整 BOM/CPL），但须落实 3 项条件；≠量产性能已验证。
**三项条件落地**：① `7a15438`（20 器件 SMD 属性）；②③ `c71f0af`（网络类线宽 + 18 封装入项目库 + 恢复提醒 + 原理图同步）。
**独立验收**：全部 15 门禁 exit=0、DRC 0 错误/0 未连接/4 warning（=H6/H7 courtyard）、ERC 0、铜层 Gerber 11 层+gbrjob+钻孔去时间戳逐字节零差异。

## 文件索引

| 文件 | 内容 | 状态 |
|---|---|---|
| `extracts/smd_attr_apply_2026-09-16.txt` | ① SMD 属性补全的执行记录 + S1–S7 实测输出（Copper 自报） | 已登记 |
| `RESULT_SMD_ATTR_2026-09-16.md` | ① SMD 属性补全的方法、验收表、回滚说明 | 已登记 |
| `RESPONSE_ROUND5_2026-09-16.md` | **给审核人员的自包含书面答复**（零内部路径）：三项注意点落实情况 + 独立复跑结果 + 仍开放的量产验证边界 | 已登记（commit `c71f0af` 之后提交） |

## 措辞边界

本目录与 `docs/tracking/OPEN_ITEMS.md` 第五轮审计节的记录**不使用「误报 / 放行 / 豁免」**；3 项均为审计提出、lead 独立复算成立的设计属性/设置项，按负责人放行意见逐条落实。量产性能（3A 温升、负载跳变、主机枚举/持续传输）仍需板回来实测，非静态检查可证。

## 验证命令环境

`PCIE_M2_KICAD_PYTHON=1`、`PCIE_M2_KICAD_CLI=/usr/bin/kicad-cli`、`PCIE_M2_KICAD_ROOT=/usr/share/kicad`、`PCIE_M2_KICAD_SYMBOLS=/usr/share/kicad/symbols`。15 个子门禁需逐个跑（无 runner）；`audit_external_pinmap` 等 3 门若缺任一 env 会回落 macOS 路径报 `KiCad CLI not found`（已知坑）。
