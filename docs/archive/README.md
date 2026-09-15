# 归档索引

本目录保存**已废弃或已否决**的历史材料。归档内容**不是当前生产输入**，不得直接放入制造包、下单包或在线 DFM 上传包；若归档文件与当前文档冲突，一律以当前文档为准。

本索引只做定位，不复制正文。当前设计/下单状态以仓库根目录 `README.md`、`docs/design/DESIGN.md`、`docs/production/JLC_ORDER_CHECKLIST.md` 和 `docs/tracking/OPEN_ITEMS.md` 为准。

## 两类归档的区别

| 目录 | 含义 | 判据 |
| --- | --- | --- |
| `abandoned_routes/` | **技术上做过**（生成过走线/几何/在线检查实验），结果方案被否决或已被取代 | 存在历史几何、CAM/DFM 上传记录或一次性操作记录 |
| `declined_optimizations/` | **评估后决定不做**，可能从未生成几何 | 重点是「实测数据 + 为什么不做 + 重做的前置条件」 |

## 索引

### abandoned_routes/

| 文件 | 状态 | 被什么取代 |
| --- | --- | --- |
| `README.md` | 子目录说明 | — |
| `jlc_1080_cam/JLC_ONLINE_CAM_2026-08-25.md` | 历史在线证据 | `JLC04161H-1080` / 0.123 mm 走线已被 `JLC04161H-3313` / 0.1575 mm 走线取代 |
| `jlc_1080_cam/JLC_ONLINE_CAM_2026-08-28.md` | 历史在线证据 | 同上；旧任务号与哈希不能用于当前 Gerber |
| `jlc_1080_cam/JLC_ONLINE_CAM_2026-08-30.md` | 历史在线证据 | 同上 |
| `jlc_1080_cam/assets/` | 原始截图 | 归档内引用的在线检查截图 |
| `mechanical_trim/EDGE_CUT_TRIM_PLAYBOOK.md` | 已完成的一次性操作 | 110 mm 板框已裁剪并同步为当前 99.3 mm PCB/DXF；仅供追溯 |

### declined_optimizations/

| 文件 | 日期 | 决定 |
| --- | --- | --- |
| `README.md` | — | 子目录说明与约定 |
| `SW_NODE_AND_RPEDET1_DECLINED_2026-09-15.md` | 2026-09-15 | SW 节点改正面、`RPEDET1` 上拉简化**均不实施** |
| `extracts/measurement_2026-09-15.txt` | 2026-09-15 | 原始实测输出（不可改写） |

## 约定

1. **归档不构成结论。** 重新启用任何归档结论，须以当前设计重新验证并新增正式记录。
2. **原始证据不可改写。** `archive/**/assets/`、`archive/**/extracts/` 中的原始截图与抽取输出保持原样；后续结论变化请在新文档或索引中追加日期化注记。
3. **不减少历史。** 清理只做归位与索引，不删除、不缩减既有证据。
