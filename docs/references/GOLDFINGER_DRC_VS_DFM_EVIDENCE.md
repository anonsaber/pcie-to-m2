# 金手指「板边间距」：立创EDA DRC 误报 vs 嘉立创 DFM 放行 — 证据与结论

> 目的：回答「为什么立创 EDA 会对 J1 金手指贴边焊盘报 DRC 错误，而嘉立创在线 DFM 却放行」。
> 结论先行：**这是规则识别的差异，不是设计缺陷。** J1 是 PCIe 金手指，焊盘贴近/到达板边是设计本意；嘉立创 DFM 识别「金手指：有」后启用金手指专属工艺规则放行（本项目 `DFMP2608300272` 实证），而立创 EDA 的 DRC 用通用「铜-板边间距」规则、不认识金手指特征，因而误报。

## 1. 争议点

- J1 焊盘 A11/A12/B11/B12 距板边约 0.2 mm，`footprint = PCIe_x8_mech_x4_active_edge_candidate`，焊盘层 `(B.Cu B.Mask)` —— 裸铜开窗、贴边，这是金手指设计本意。
- 立创 EDA DRC 用通用 1oz 铜厚规则（板边铜间距约 0.3 mm）报错。
- 嘉立创在线 DFM（任务 `DFMP2608300272`）识别「金手指：有」，全部危险 = 0，放行。

## 2. 官方证据链（第一手，来源：嘉立创/JLCPCB 官方）

| 来源 | URL | 原文要点 | 证明什么 |
| --- | --- | --- | --- |
| 嘉立创/JLCPCB 官方 PCB 能力页 | https://jlcpcb.com/capabilities/pcb-capabilities | **Castellated Holes**：「metalized half-holes on PCB edges … daughter boards soldered onto carrier PCBs」；**Plated Edges**：「copper-plated and ENIG treated」 | 金属到达/覆盖板边是**官方认可的正规制造特征**，有专门工艺规则；不能拿通用 DRC 间距规则一概而论 |
| 嘉立创国内金手指 CAM 开窗规则 | https://www.jlc.com/portal/q7i23451.html | 「金手指默认开窗，识别区域会**延伸到板边**」 | 金手指开窗延伸至板边是被官方明确定义的行为 |
| 嘉立创国内金手指斜边 | https://www.jlc.com/portal/t6i10579.html | 30°/45° 斜边、开窗、板厚与尺寸规则 | 金手指是受工艺管控的专项特征（含斜边/倒角） |
| 嘉立创表面处理限制 | https://www.jlc.com/portal/q6i182.html | 常规刚性板只做**沉金软金**（ENIG），不提供电镀硬金 | 对应 J1 焊盘 `B.Cu+B.Mask` 裸铜开窗（沉金），与官方工艺一致 |
| 本项目 DFM 实证 | `docs/tracking/OPEN_ITEMS.md`（`DFMP2608300272`） | 在线识别「金手指：有」，4 层/1.6 mm/99.3×38 mm，**全部危险数 = 0** | 同一 J1 在嘉立创 DFM 下被明确识别并放行 |

## 3. 结论

- **嘉立创 DFM** 识别「金手指：有」后，对金手指区域启用专属工艺规则（开窗延伸至板边、沉金处理），不再套通用「铜-板边间距」规则 → 放行。
- **立创 EDA DRC** 使用通用铜-板边间距规则，不识别「金手指」特征 → 把设计本意的贴边误判为违规。
- **不是设计错误**：本项目源 KiCad 工程本机 `kicad-cli pcb drc` 实测 0 violations，且嘉立创 DFM 全危险 0，机械/电气交叉审计均 PASS。

## 4. 解决方案建议

1. **首板下单不必改板**：J1 贴边是设计本意，嘉立创 DFM 已放行；如需走立创 EDA 下单，直接以嘉立创 DFM 结果为准，忽略立创 EDA 对该区域的通用 DRC 报错。
2. **若坚持消掉立创 EDA 报错**：在立创 EDA 的 DRC 规则里为 J1 金手指区域**单独豁免**「铜-板边间距」规则（或将 J1 对应板边段的板边间距规则放宽），保持全局 0.3 mm 规则不变。
3. **下单工艺参数**：订单选择「金手指」+「沉金」工艺，与嘉立创 DFM 识别一致，避免工艺选择与文件特征不匹配。