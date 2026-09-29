# 第五轮审计②③ 落地结果（RESULT，2026-09-16）

基线：`7a15438`（① SMD 属性）→ 本提交 `c71f0af`（②③ 原子）→ `988e09d`（收官文档）。
执行：Copper（板内迁移 / 脚本 / 门禁）+ Lead（sch 同步 / DRC / ERC / Gerber / 提交 / 推送）。

## 改动面（git numstat）
| 文件 | 改动 |
|---|---|
| `PCIe_to_M2.kicad_pcb` | 18 行（18 位号 lib_id 改指 `Production:PCIE_M2_<ref>@20260916`，纯改指零几何改动） |
| `PCIe_to_M2.kicad_pro` | 2 行（② `PCIE_DIFF` net class `track_width`/`diff_pair_width` 0.123→0.1575m；③ `lib_footprint_mismatch` ignore→warning） |
| `PCIe_to_M2.kicad_sch` | 18 行（18 符号 Footprint 属性同步，零连线漂移） |
| `libraries/Production.pretty/PCIE_M2_*.kicad_mod` | 18 新增（板内几何逐位等价副本，122/124 行） |
| `tools/verify_lib_footprint_equivalence.py` | 新增（保留入主干，Lead 同款逻辑） |

## ② 差分网络类线宽同步
- `PCIE_DIFF` `track_width`/`diff_pair_width` 0.123→0.1575 m（= 0.123→0.1575 mm，与在板 467 条 0.1575 铜一致）。
- 零铜层改动。`audit_high_speed_lengths` 九对 P/N 长度与 skew 与改前基线逐项一致。

## ③ 18 封装转存项目库 + 恢复提醒
- 18 位号 `lib_id` 改指 `Production:PCIE_M2_<ref>@20260916`；新增 18 个库文件与板内几何逐位等价。
- `tools/verify_lib_footprint_equivalence.py` 25/25 PASS（18 新 + 7 既有本地，含 pad 数/角/位置/F.Cu 多边形 ≤1e-7 mm²）。
- `.kicad_pro` `lib_footprint_mismatch` 由 `ignore` 恢复 `warning`：18 位号迁移后 0 违规，`verify_export_ready` FAIL→PASS。
- 既有本地封装 H3/H4/H5（Custom）与 J1/U1/L1（Production）维持原引用（本地副本与库副本一致，无新增 mismatch）。

## 验收（Lead 独立复跑，不采信自报）
1. 全 15 门（14 老 + audit_document_drift）exit=0，`verify_export_ready` PASS。
2. `kicad-cli pcb drc --severity-all --refill-zones` = 0 unconnected / 4 warning（= H6/H7 courtyard，⑪ A-1 基线，非 ②③ 新增）；`lib_footprint_mismatch` 0 违规。
3. `kicad-cli sch erc --severity-all` = 0。
4. 铜层 Gerber 11 层 + .gbrjob + 钻孔去时间戳逐字节零差异（②③ 不改铜，与 ① 基线一致）。
5. `tools/verify_lib_footprint_equivalence.py` 25/25 PASS。

## 复现
`docs/reference/external_audit_round5/extracts/second_third_gates_2026-09-16.txt` §4 复现命令。
