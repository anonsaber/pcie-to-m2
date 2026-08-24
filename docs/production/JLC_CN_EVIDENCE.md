# 嘉立创国内站证据矩阵

本文固定记录“元件和工艺结论来自哪里、证明了什么、还没有证明什么”。更新日期：`2026-08-24`。

## 1. 证据规则

本项目只把以下来源视为嘉立创国内证据：

1. `https://www.jlc.com/` 及其官方 PCB 工艺页面；
2. 从 `jlc.com` 官方站群入口进入的嘉立创 SMT 元件库 `https://www.jlc-smt.com/`；
3. 由上述国内元件详情页直接链接的数据手册或机械图纸，例如 `atta.szlcsc.com` 文件。

`jlcpcb.com` 全球站页面不作为本项目的元件尺寸、功能或性能依据。制造商资料可以用于二次核对，但不能替代嘉立创国内料号、封装和装配状态的核对。

本文使用四种证据状态：

| 状态 | 含义 |
| --- | --- |
| `本地设计通过` | KiCad/ERC/DRC/网络或脚本能够确定的事实。它不证明实物一定工作。 |
| `国内目录已核验` | 2026-08-24 在嘉立创国内 SMT 元件库中逐料号看到了匹配的型号、封装和列出的关键参数。 |
| `需嘉立创人工确认` | 公开规则不足、互相矛盾，或涉及订单工程处理，不能由本项目自行推断。 |
| `需首板实测` | 只能通过实际装配、上电、温升或链路测试确认。 |

库存、价格和基础库/扩展库分类会变化。即使本文记录为“国内目录已核验”，每次下单仍必须重新上传 BOM/CPL 并复查。

## 2. 元件逐项核验

下表覆盖当前 14 条合并 BOM 行和 21 个实际贴装位号。尺寸栏只记录国内详情页明确给出的尺寸或封装；不把未显示的机械尺寸猜成已确认值。

| 位号 | 嘉立创料号 / 制造商型号 | 国内站核验到的功能和性能 | 国内站核验到的尺寸/封装 | 设计交叉核对 | 状态 |
| --- | --- | --- | --- | --- | --- |
| `J2` | [`C601195`](https://www.jlc-smt.com/lcsc/detail/C601195.html) / UMAX `91302-42-067RDM` | M.2 M-Key 母座，67P，卧贴，带柱 | 0.5 mm 间距，板上高度 4.2 mm，`SMD,P=0.5mm`；详情页链接 UMAX 图纸 | 原理图、PCB、BOM 均为 C601195；CPL 为 Top/90°；1 脚和插卡方向还要首件确认 | `国内目录已核验` + `需首板实测` |
| `U1` | [`C259730`](https://www.jlc-smt.com/lcsc/detail/C259730.html) / Richtek `RT8296AHZSP` | 同步降压，4.5-23 V 输入，0.8-20 V 可调输出，3 A，340 kHz，外部补偿/软启动 | `SOP-8-EP` | 原理图引脚、PCB 封装、BOM 料号一致；输出稳定性和热裕量未由 ERC/DRC 证明 | `国内目录已核验` + `需首板实测` |
| `L1` | [`C3002639`](https://www.jlc-smt.com/lcsc/detail/C3002639.html) / CENKER `CKST0603-10uH/M` | 10 uH +/-20%，额定电流 4 A，饱和电流 5 A，DCR 最大 68 mOhm | 器件最大 7.4 x 6.6 x 3.0 mm；国内详情页链接图纸给出的推荐焊盘为中心距 6.05 mm、单焊盘 2.35 x 3.5 mm | 2026-08-24 已将正式 KiCad 封装和局部走线改为该推荐焊盘；DRC 重新通过 | `国内目录已核验` + `本地设计通过` + `需首板实测` |
| `CIN1/CIN2` | [`C5449000`](https://www.jlc-smt.com/lcsc/detail/C5449000.html) / CCTC `TCC1206X7R106K500HT` | 10 uF +/-10%，50 V，X7R | 1206 | 原理图/PCB/BOM 均为 1206 与 C5449000；直流偏压后的有效容量仍需验证 | `国内目录已核验` + `需首板实测` |
| `COUT1/COUT2/C_M2_1/C_M2_2` | [`C76637`](https://www.jlc-smt.com/lcsc/detail/C76637.html) / TDK `C2012X5R1C226KT000E` | 22 uF +/-10%，16 V，X5R | 0805；详情页所链接 TDK 资料给出本体约 2.0 x 1.25 mm | 原理图/PCB/BOM 均统一为 `Capacitor_SMD:C_0805_2012Metric` 和 C76637；焊盘采用 KiCad IPC nominal 0805，瞬态和直流偏压余量需实测 | `国内目录已核验` + `本地设计通过` + `需首板实测` |
| `CBOOT1/CSS1/C_M2_3/C_M2_4` | [`C282519`](https://www.jlc-smt.com/lcsc/detail/C282519.html) / CCTC `TCC0603X7R104K500CT` | 100 nF +/-10%，50 V，X7R | 0603 | 原理图/PCB/BOM 值、封装和料号一致 | `国内目录已核验` + `需首板实测` |
| `CCOMP1` | [`C1613`](https://www.jlc-smt.com/lcsc/detail/C1613.html) / Samsung `CL10B332KB8NNNC` | 3.3 nF +/-10%，50 V，X7R | 0603 | 与 RT8296A 补偿网络、原理图/PCB/BOM 一致；环路稳定性需实测 | `国内目录已核验` + `需首板实测` |
| `RFB1` | [`C23242`](https://www.jlc-smt.com/lcsc/detail/C23242.html) / UNI-ROYAL `0603WAF7502T5E` | 75 kOhm +/-1%，0.1 W，75 V | 0603 | 原理图/PCB/BOM 一致 | `国内目录已核验` |
| `RFB2` | [`C23352`](https://www.jlc-smt.com/lcsc/detail/C23352.html) / UNI-ROYAL `0603WAF2402T5E` | 24 kOhm +/-1%，0.1 W，75 V | 0603 | 原理图/PCB/BOM 一致 | `国内目录已核验` |
| `RCOMP1` | [`C22797`](https://www.jlc-smt.com/lcsc/detail/C22797.html) / UNI-ROYAL `0603WAF1302T5E` | 13 kOhm +/-1%，0.1 W，75 V | 0603 | 原理图/PCB/BOM 一致；补偿网络稳定性需实测 | `国内目录已核验` + `需首板实测` |
| `REN1` | [`C25803`](https://www.jlc-smt.com/lcsc/detail/C25803.html) / UNI-ROYAL `0603WAF1003T5E` | 100 kOhm +/-1%，0.1 W，75 V | 0603 | 原理图/PCB/BOM 一致；启动行为需实测 | `国内目录已核验` + `需首板实测` |
| `RACT1` | [`C4190`](https://www.jlc-smt.com/lcsc/detail/C4190.html) / UNI-ROYAL `0603WAF2201T5E` | 2.2 kOhm +/-1%，0.1 W，75 V | 0603 | 原理图、PCB 元数据和 BOM 已统一为 2.2 kOhm | `国内目录已核验` |
| `RPEDET1` | [`C23162`](https://www.jlc-smt.com/lcsc/detail/C23162.html) / UNI-ROYAL `0603WAF4701T5E` | 4.7 kOhm +/-1%，0.1 W，75 V | 0603 | 原理图/PCB/BOM 和 PEDET 网络一致 | `国内目录已核验` |
| `DACT1` | [`C84267`](https://www.jlc-smt.com/lcsc/detail/C84267.html) / NationStar `NCD0603G1` | 翠绿色 LED，Vf 2.6-3.6 V，20 mA 测试，72 mW，515-530 nm | 0603 | 原理图/PCB/BOM 一致；CPL 为 Top/180°；实际极性、亮度和活动行为需首件确认 | `国内目录已核验` + `需首板实测` |

`CP` 是 DNP（不装配）调试位，不出现在当前装配 BOM/CPL 中。

### 2.1 当前国内库在线快照

`2026-08-24 14:30 CST` 使用已登录的嘉立创国内 SMT 元件库逐页重新读取全部 14 个 C-number。14/14 页面的商品编号、制造商型号和封装均与上表及正式 BOM 相符。库存只说明该时刻页面有货，不能替代下单时复查。

| C-number | 库类别 | 页面库存快照 |
| --- | --- | ---: |
| `C601195` | 扩展库 | 790 |
| `C259730` | 扩展库 | 6,117 |
| `C3002639` | 扩展库 | 9,617 |
| `C5449000` | 扩展库 | 168,563 |
| `C76637` | 扩展库 | 10,339 |
| `C282519` | 扩展库 | 2,603,503 |
| `C1613` | 基础库 | 332,946 |
| `C23242` | 基础库 | 846,203 |
| `C23352` | 基础库 | 699,130 |
| `C22797` | 基础库 | 545,595 |
| `C25803` | 基础库 | 23,036,507 |
| `C4190` | 基础库 | 5,721,290 |
| `C23162` | 基础库 | 31,341,392 |
| `C84267` | 扩展库 | 1,143,941 |

## 3. 原理图、PCB、BOM/CPL 的交叉验证

任何一处发生变化，都必须让另外两处重新接受检查：

1. 原理图定义位号、值、连接关系和嘉立创料号；
2. PCB 定义实际焊盘、封装方向、铜箔和位置；
3. 生成的 BOM/CPL 定义嘉立创将购买什么、贴在哪里、以什么角度贴装。

本机有 KiCad 10.0.5，可直接运行项目脚本。文档编辑环境如果没有 KiCad，只能修改说明文字，不得把检查状态改为 PASS；应在有 KiCad 的机器上重新运行：

```text
python3 tools/verify_schematic_pcb_parity.py
python3 tools/audit_external_pinmap.py
python3 tools/audit_documented_bom.py
python3 tools/generate_jlc_bom_cpl.py
python3 tools/verify_outline_sync.py
python3 tools/audit_reference_continuity.py
python3 tools/audit_high_speed_lengths.py
python3 tools/audit_j1_dummy_no_copper.py
python3 tools/audit_j2_orientation.py
/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli sch erc --exit-code-violations PCIe_to_M2.kicad_sch
/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli pcb drc --exit-code-violations PCIe_to_M2.kicad_pcb
```

通过 ERC/DRC 只表示规则检查没有发现问题，不表示电源一定稳定、连接器一定装得对，也不表示 PCIe 链路一定能训练成功。

## 4. J1 金手指与倒角证据

嘉立创国内官方页面：

- [PCB/FPC/SMT 工艺加工能力](https://www.jlc.com/portal/vtechnology.html)
- [金手指斜边设计注意事项](https://www.jlc.com/portal/server_guide_10579.html)

2026-08-24 观察到的公开规则：

- 金手指必须开阻焊窗；未开窗时嘉立创可能默认处理。
- 斜边角度可选 30° 或 45°，官方页面建议优先 30°以减小插拔阻力。
- 斜边板厚需至少 0.4 mm；本项目为 1.6 mm。
- 官方正文写明斜边后单片或拼板长宽均不得低于 50 mm；本项目约 110 x 38 mm，宽度低于 50 mm。
- 同一页面的公开问答又对一块 94.2 x 37 mm、PCIe x8 金手指板回复：板厚超过 0.6 mm 时可以加工。

因此公开资料对本项目尺寸给出了互相冲突的信号，不能自行宣布可制造。以下问题必须由嘉立创针对当前 Gerber 人工答复：

本地设计已经把 x8-only dummy 舌片设为四层禁铜 rule area；自动检查确认该区没有焊盘、走线、过孔、铺铜或阻焊开窗。这证明当前 KiCad/Gerber 意图明确，但不证明嘉立创 CAM 不会自动扩展金手指开窗或镀层。

1. 是否接受约 110 x 38 x 1.6 mm 的单板或指定拼板进行金手指斜边；若需要拼板，金手指边如何朝外安排？
2. 是否接受“x8 机械长度、只有前 x4 为有效金手指”的结构？
3. 后半段 dummy 区必须保持无铜、无阻焊开窗、无金手指镀层，嘉立创 CAM 是否会自动增加或扩展铜/开窗/电镀？
4. 能否只对有效 x4 接触区采用金手指工艺，并对整条插入边做 30°斜边？
5. 下单应选择硬金还是沉金金手指；可提供的镍/金厚度、斜边余厚和公差是什么？

在收到针对当前文件的明确回复前，J1 保持 `需嘉立创人工确认`，不得放行生产。

## 5. 首板放行边界

首板下单前必须同时满足：

- 本文所有装配料号仍能在嘉立创国内 SMT 库中匹配到相同 MPN 和封装；
- 当前 BOM/CPL 重新上传后没有替代、方向或封装警告；
- 嘉立创书面接受第 4 节的 J1 结构与倒角；
- ERC、DRC、原理图/PCB 网络一致性、PCB/DXF 外形同步和参考平面检查全部重新通过；
- 下单参数、Gerber、钻孔、BOM、CPL 和本文记录的是同一版 Git 提交。

当前待提交给嘉立创预审的本地包为 `fabrication/jlcdfm_preview_2026-08-24/PCIe_to_M2_GERBER_DRILL_PREVIEW_2026-08-24.zip`。它是制造确认输入，不是已获批准的下单包。

该包必须由 `python3 tools/generate_manufacturing_preview.py --date 2026-08-24` 生成。同目录 `MANIFEST.json` 固定记录正式原理图、PCB、DXF、项目文档、生产封装、验证工具、BOM/CPL、每项检查和包内文件哈希；缺少清单或哈希不一致时不得用于预审或下单。

首板到货后仍必须执行 `POWER_VALIDATION.md`，并实测 J2 插卡方向、3.3 V 启动/纹波/温升、LED 极性与行为、PCIe Gen3 链路速率和 x4 宽度。
