# J1 金手指斜边与禁铜要求

本文固定 J1 插入边的机械斜边、内层禁铜和嘉立创放行边界。它是强制设计约束，不是嘉立创已经接受当前订单的证明。

## 1. 必须区分的两种几何

- `Edge.Cuts` 中金手指舌片两端的 `0.50 mm x 45°` 小切角是**俯视外形切角**。它来自 KiCad `Connector_PCBEdge:BUS_PCIexpress_x8`，与 PCIe CEM 图中的典型角部切角一致，必须保留。
- 制造商所说的金手指斜边/倒角是沿 **PCB 厚度方向**磨出的斜面。它不应被画成俯视 `Edge.Cuts` 三角形，而应由制造选项、制造说明和 CAM 审查定义。

## 2. PCIe 机械基线

公开可查的 PCI Express Card Electromechanical Specification Figure 5-3 给出的卡边截面基线为：

- 成品焊盘区域板厚 `1.57 mm`；
- 插入端余厚 `0.70 +/- 0.05 mm`；
- 厚度方向斜边角度 `20° +/- 5°`；
- 从插入边向板内的斜面深度 `1.30 +/- 0.25 mm`；
- 俯视角部切角 `0.50 mm x 45° TYP`；
- 切削后的斜边不得有毛刺。

本项目把最大斜面深度 `1.55 mm` 向上取整为 `1.60 mm` 内层禁铜深度。该取整包含 `0.05 mm` 设计余量，但不替代制造商的最终公差确认。

## 3. 当前 KiCad 实现

- J1 插入边名义坐标为 `Y = 38.00 mm`。
- 内层禁铜 rule area 名称为 `J1_BEVEL_INNER_COPPER_KEEPOUT`。
- 禁铜范围为 `X = 47.90..99.35 mm`、`Y = 36.40..38.10 mm`。
- 禁止层为 `In1.Cu` 和 `In2.Cu`；禁止焊盘、走线、过孔和铺铜。
- 该范围覆盖完整 x8 机械插入边，包括有效 x4 金手指、键槽间隙和 x8-only dummy 舌片。
- 有效 x4 的 `F.Cu` / `B.Cu` 表面金手指是有意保留的接触铜，不受内层禁铜 rule area 删除。
- x8-only dummy 区另有 `J1_DUMMY_ALL_COPPER_KEEPOUT`，继续禁止四层铜和表面阻焊开窗。

## 4. 强制禁止行为

以下行为没有例外；如确需改变，必须先取得新的标准/制造证据、更新本文和自动检查，再重新执行完整制造预览：

1. **禁止**在 J1 插入边内侧 `1.60 mm` 范围的 `In1.Cu` 或 `In2.Cu` 放置铜皮、走线、焊盘或过孔。
2. **禁止**把俯视 `0.50 mm x 45°` 角部切角当作厚度方向斜边已经完成。
3. **禁止**为了表达厚度方向斜边而把整条插入边画成俯视斜线、三角缺口或圆弧。
4. **禁止**删除或任意改变来自 PCIe/KiCad 模板的角部切角、键槽和金手指垂直位置。
5. **禁止**在 x8-only dummy 舌片增加任何层铜、焊盘、走线、过孔或金手指镀层。无铜区域是否盖绿油不是电气放行条件，但不得用绿油掩盖铜或金属。
6. **禁止**依赖嘉立创 CAM 自动削短焊盘、自动扩大阻焊开窗或自动判断 dummy 镀层范围来修复设计。
7. **禁止**把嘉立创公开的 `30°/45°` 常规斜边直接声明为满足 PCIe CEM `20° +/- 5°`；采用 `30°` 时必须由项目负责人把偏差明确接受为首板机械试验例外。
8. **禁止**在拼板时让金手指朝向拼板内部，或让 V-cut、邮票孔、工艺边遮挡/穿过插入边。
9. **禁止**在 `tools/audit_j1_dummy_no_copper.py`、DRC 或制造预览失败时发布下单包。
10. **禁止**把嘉立创 30° 斜边写成符合 PCIe CEM `20° +/-5°`；30° 只能作为项目负责人明确接受的首板机械偏差。
11. **禁止**把嘉立创 1/2 µin 沉金软金写成电镀硬金或等同于约 30 µin 硬金的插拔寿命。
12. **禁止**在未测量有效金手指区域厚度时插入首板；实测不在 `1.44..1.70 mm` 范围内的板不得进入插槽试验。
13. **禁止**把“盖绿油”当作 dummy 无铜的证明；必须独立审计四层铜和 CAM 金属闪现。无铜 dummy 露出 FR-4 基材已经由嘉立创官方资料证明仍保持绝缘。

## 5. 嘉立创公开规则与冲突

嘉立创国内官方资料要求金手指开阻焊窗，斜边平齐区域不得有其他线路、焊盘或铜面，多层板金手指位置的内层不得留铜；拼板时金手指必须朝外。公开页面同时出现以下未统一口径：

- 技术页介绍 `30°` 和 `45°`，并建议优先 `30°`；
- 页面公开回复又称角度是固定工艺，不能指定；
- 正文要求斜边后长宽不低于 `50 mm`；2026-07-25 官方回复则接受 `94.2 x 37 mm`、板厚大于 `0.6 mm` 的 PCIe x8 板。

另有以下可以直接使用的公开规则：

- 阻焊开窗不等于露铜；只有开窗与外层线路铜重合才会露铜并获得所选表面处理。因此当前 dummy 无铜区不镀金已经由工艺规则和本地铜层审计共同证明。
- 2026-07-20 工艺更新会把识别到的金手指开窗延伸到板边。嘉立创另有官方资料明确说明：开窗超出铜面只会露基材，无铜开窗不会产生沉金；FR-4 基材本身具有良好的电气绝缘性能。因此 dummy 盖绿油或露基材均可接受，但任何铜或金属闪现都禁止。
- 嘉立创常规刚性 PCB 只提供 1/2 µin 沉金软金，不提供约 30 µin 电镀硬金；本项目若使用嘉立创，只能作为低插拔次数首板方案。
- 嘉立创刚性板厚 >=1.0 mm 的公开公差为 +/-10%。PCIe 卡边按 1.57 mm 和 Figure 6-5 通用 +/-0.13 mm 管理，首板允许进入插槽试验的实测范围为 `1.44..1.70 mm`。

### 5.1 人工采信决定：板尺寸 PASS

2026-08-25，项目负责人明确要求采信上述 2026-07-25 嘉立创官方回复。当前板为 `99.3 x 38 x 1.6 mm`，三项尺寸分别满足 `99.3 >= 94.2`、`38 >= 37`、`1.6 > 0.6`，并采用 PCIe x8 机械板边。因此“本板尺寸是否允许做金手指斜边”标记为 **PASS**，不再作为发布阻塞项。

此 PASS 只覆盖板尺寸/板厚加工能力，不覆盖 PCIe CEM `20° +/-5°` 与嘉立创 `30°/45°` 的角度差异。x8 mechanical/x4 active 已由 PCIe CEM 实现说明标记为标准结构 PASS；dummy 无铜、无镀层和 FR-4 绝缘性已由本地审计与嘉立创官方资料标记为 PASS。

### 5.2 标准结构与 dummy 镀层 PASS

PCIe CEM 5.1 明确允许电气长度小于机械外形，并以 x4 electrical / x16 mechanical、x4 后方手指可不放置为实现例。本项目 x4 electrical / x8 mechanical 采用同一规则，A1..A32/B1..B32 完整，PRSNT1# 接 x4 的 B31，因此标准结构标记为 **PASS**。

嘉立创规则说明阻焊开窗只有与外层铜重合时才会形成露铜/沉金；无铜开窗只露 FR-4 基材，且 FR-4 具有良好的电气绝缘性能。当前 x8-only dummy 四层无铜，所以 dummy 无镀层、无导电接触和绝缘要求均标记为 **PASS**。绿油只作为附加保护和外观，不是该 PASS 的前提。

### 5.3 30° 沉金首板不是 CEM 完全符合

公开资料已经足以确认嘉立创可加工本尺寸 PCIe x8 斜边，但没有证据表明其 30° 常规斜边等同于 PCIe CEM `20° +/-5°`。公开资料也明确嘉立创不提供硬金。2026-08-25，项目负责人明确接受 30° + 2 µin 沉金软金作为低插拔次数首板方案；该决定关闭首板下单偏差关卡，但不表示通过 PCIe CEM 合规或量产耐久验证。

## 6. 自动验证

```text
python3 tools/audit_j1_dummy_no_copper.py
python3 tools/verify_outline_sync.py
/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli pcb drc --refill-zones --exit-code-violations PCIe_to_M2.kicad_pcb
python3 tools/generate_manufacturing_preview.py --date YYYY-MM-DD
```

`audit_j1_dummy_no_copper.py` 必须同时证明：

- J1 只有 A1-A32、B1-B32 共 64 个有效 x4 接触焊盘；
- dummy 区四层无铜且无表面阻焊开窗；
- 完整 x8 插入边的两个内层均有 `1.60 mm` 无铜带。

## 7. 证据来源

- PCI-SIG 最新 CEM 规范入口：https://pcisig.com/PCIExpress/Specs/CEM/CardElectromechanical_5.1_1.0
- PCIe CEM 5.1 公开可读版本，Section 3.2、Figure 6-5、Section 11.2：https://studylib.net/doc/28475669/pci-express-card-electromechanical-specification-revision...
- 公开 PCIe CEM Rev. 1.2 PDF，Figure 5-3（卡边尺寸）：https://www.pedestrian.com.cn/_downloads/c39b0aace5fdb29356a8a917948fec41/PCIE_V2.0.pdf
- 嘉立创制造工艺要求：https://www.jlc.com/portal/1/serviceGuide
- 嘉立创金手指斜边设计注意事项：https://www.jlc.com/portal/t6i10579.html
- 嘉立创金手指斜边加工说明：https://www.jlc.com/portal/server_guide_41937.html
- 嘉立创 2026-07-20 金手指默认开窗更新：https://www.jlc.com/portal/q7i23451.html
- 嘉立创 PCB 工艺能力与板厚公差：https://www.jlc.com/portal/vtechnology.html
- 嘉立创阻焊基本设计（无铜开窗只露基材）：https://www.jlc.com/portal/q7i34402.html
- 嘉立创无铜开窗官方回复：https://www.jlc.com/portal/q1i54371.html
- 嘉立创 FR-4 电气绝缘性能：https://www.jlc.com/portal/q7i42984.html
- 嘉立创沉金/硬金区别：https://www.jlc.com/portal/q6i182.html

论坛、问答和实物照片只能作为发现风险的线索，不能单独覆盖上述标准尺寸、嘉立创正式工艺页或当前 Gerber 的人工审查结果。
