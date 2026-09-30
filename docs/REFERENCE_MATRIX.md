# PCIe 转 M.2 参考矩阵

外部数据手册、标准和制造参考资料。

## 1. 机械与连接器参考

| 主题 | 参考资料 | 备注 |
| --- | --- | --- |
| M.2 插座 J2 | 嘉立创国内 `C601195` / UMAX `91302-42-067RDM`：https://www.jlc-smt.com/lcsc/detail/C601195.html | 已放置在 PCB 上；4.2 mm、67P、M-key。锁定前确认 BOM/CPL 接受情况。 |
| M.2 插座图纸 | `datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf` | 确认 UMAX 91302-42、4.2 mm、67 个触点和 M 键标识（key-ID M）。 |
| M.2 插座几何参考 | TE `1-2199230-5` / LCSC `C590854`：https://www.lcsc.com/product-detail/C590854.html | 仅作为原始几何参考。 |
| M.2 TE 图纸 | `datasheets/te/TE_2199230_customer_drawing_sparkfun.pdf` | 次级交叉核对。 |
| PCIe M.2 标准 | https://pcisig.com/specification-overview/pci-express-m2 | 标准概览。 |
| M.2 引脚说明 | congatec AN43：https://www.congatec.com/fileadmin/user_upload/Documents/Application_Notes/AN43_M.2_Pinout_Descriptions_and_Reference_Designs.pdf | 公开引脚定义（pinout）参考。 |
| 载板先例 | OCP PCIe M.2：https://www.opencompute.org/documents/facebook-microsoft-pcie-m2-carrier-card | 仅为先例，不是复制目标。 |
| KiCad PCB-edge 库 | https://kicad.github.io/footprints/Connector_PCBEdge.html | 标准 PCIe 板边封装（edge footprint）参考。 |
| PCI-SIG CEM 5.1 入口 | https://pcisig.com/PCIExpress/Specs/CEM/CardElectromechanical_5.1_1.0 | PCI-SIG 官方规范入口；用于确认 CEM 是板边机械控制规范。 |
| PCIe CEM Figure 5-3 | https://www.pedestrian.com.cn/_downloads/c39b0aace5fdb29356a8a917948fec41/PCIE_V2.0.pdf | 公开旧版规范镜像；卡边截面为 20° +/-5°、0.70 +/-0.05 mm 余厚、1.30 +/-0.25 mm 斜面深度，俯视角部切角 0.50 mm x 45°。 |

## 2. 电源参考

| 主题 | 参考资料 | 备注 |
| --- | --- | --- |
| 降压 IC 数据手册 | `datasheets/richtek/RT8296A_DS8296A-07.pdf` | Richtek 关于引脚定义（pinout）、3.3 V 参考参数、布局和热行为的主要来源。 |
| 降压 IC 嘉立创国内页 | `C259730`：https://www.jlc-smt.com/lcsc/detail/C259730.html | 4.5-23 V、3 A、340 kHz、SOP-8-EP。 |
| 电感 L1 | `C3002648` / CKST0605-4.7uH/M：https://www.jlc-smt.com/lcsc/detail/C3002648.html | 4.7 uH、5.7 A/8.0 A、30 mΩ；焊盘几何与 CKST0603 完全相同。 |
| 输入电容 CIN1/2 | `C5449000` / 10 uF 50 V 1206 X7R：https://www.lcsc.com/product-detail/C5449000.html | 验证直流偏压（DC bias）。 |
| 输出电容 COUT1/2 | `C76637` / TDK 22 uF 16 V 0805 X5R | 在线 JLC Standard-PCBA 预览已接受；验证有效电容值。 |
| 自举电容（Bootstrap） | `C282519` / CCTC 100 nF 50 V 0603 X7R | `CBOOT1`；遵循 RT8296A 3.3 V 应用电路。 |
| 软启动电容（Soft-start） | `C282519` / CCTC 100 nF 50 V 0603 X7R | `CSS1`；在线 JLC Standard-PCBA 预览已接受。 |
| 补偿电容（Compensation） | `C1613` / 3.3 nF 50 V 0603 X7R：https://www.jlc-smt.com/lcsc/detail/C1613.html | `CCOMP1`。 |
| MT7916 电源参考 | AsiaRF AW7916-AED：https://asiarf.com/product/wi-fi-6e-m-2-ae-key-module-mt7916-aw7916-aed/ | 最大约 9 W，建议 3 A，最小 2.5 A。AE-key 参考，不是用户确认的 M-key 卡。 |

## 3. 制造参考

| 主题 | 参考资料 | 备注 |
| --- | --- | --- |
| 嘉立创国内 PCB 能力 | https://www.jlc.com/portal/vtechnology.html | 下单前重新核查。 |
| 嘉立创国内装配能力 | https://www.jlc-smt.com/vtechnology | PCBA 类别检查。 |
| 嘉立创国内金手指斜边 | https://www.jlc.com/portal/t6i10579.html | 30°/45°、开窗、板厚和尺寸；项目负责人已采信 2026-07-25 官方回复，本板尺寸加工能力为 PASS。2026-09-09 当前免费券首板决定不做厚度方向斜边；该资料保留作风险基线和未来版本参考。 |
| 嘉立创金手指 CAM 开窗规则 | https://www.jlc.com/portal/q7i23451.html | 金手指默认开窗，识别区域会延伸到板边。 |
| 嘉立创/JLCPCB 官方 PCB 能力 | https://jlcpcb.com/capabilities/pcb-capabilities | Castellated Holes 与 Plated Edges 是不同于 PCIe 金手指的工艺，只作能力背景，不作为 J1 板边间距的直接放行证据。 |
| 嘉立创阻焊基本设计 | https://www.jlc.com/portal/q7i34402.html | 无铜区域开窗只露基材，表面处理只发生在与外层铜重合的区域。 |
| 嘉立创无铜开窗官方回复 | https://www.jlc.com/portal/q1i54371.html | 明确说明无铜面只开窗得到未印阻焊油墨的玻纤基材。 |
| 嘉立创 FR-4 板材说明 | https://www.jlc.com/portal/q7i42984.html | FR-4 具有优良电气绝缘性能；与无铜审计共同关闭 dummy 绿油阻塞。 |
| 嘉立创 PCB/SMT 拼板能力 | https://www.jlc.com/portal/vtechnology.html | V-cut 最小拼板尺寸 70 mm；邮票孔拼板供 SMT 使用时要求 5 mm 工艺边。 |
| 嘉立创拼板操作流程 | https://www.jlc.com/portal/server_guide_4069.html | 用于核对工艺边、拼板方向和金手指向外要求。 |
| 嘉立创 V-cut 分板说明 | https://www.jlc.com/portal/server_guide_40953.html | 用于核对贴片后分板和 V-cut 周边约束。 |
| 嘉立创表面处理限制 | https://www.jlc.com/portal/q6i182.html | 嘉立创常规刚性板不提供电镀硬金；本项目若在嘉立创首板，只能采用沉金软金并限制插拔次数。 |
| J1 斜边强制规则 | `../production/J1_BEVEL_REQUIREMENTS.md` | 固定 1.60 mm 内层禁铜、俯视切角与厚度斜边区别以及禁止行为。 |
| 嘉立创官网 | https://www.jlc.com/ | 国内站入口；用于确认 PCB 智造、SMT 和官方服务入口，不代表具体订单已获批准。 |
| 嘉立创国内 SMT 元件库 | https://www.jlc-smt.com/lcsc/index | 页面标注“仅用于嘉立创 SMT 焊接”；提供器件搜索、BOM 备料和申请可贴器件入口。库存、扩展库和费用仍需登录订单页确认。 |
| 嘉立创国内阻抗工具 | https://tools.jlc.com/jlcTools/index.html#/impedanceCalculatenew | 最终订单层叠和阻抗参数仍需重新确认。 |
| 嘉立创国内证据矩阵 | `../production/JLC_CN_EVIDENCE.md` | 2026-08-24 逐料号和 J1 工艺核验记录。 |

## 4. 当前解读

- 完整 PCIe Gen3 x4 转 M-key 设计。
- 对于预期的 MT7916 方向，RT8296AHZSP / C259730 / 3 A 是合理的首个原型电源设计，但不是通用电源轨方案。
- 用户已确认目标 MT7916 卡采用标准 M.2 M-Key 2280 外形；确切 PCIe 功能和热行为在首板后验证，作为量产放行关卡而非首板下单阻塞项。
- J1 为 x8 机械（mechanical）/ x4 有效（active）；PCIe CEM 明确允许电气长度小于机械外形，因此标准结构为 PASS。dummy 无铜/不镀金/保持绝缘为证据 PASS，盖绿油或露 FR-4 均可接受。2026-09-09 当前首板采用不做厚度方向斜边、1 µin 沉金的低插拔次数方案；不得声明 CEM 合规或量产耐久通过。
- J2 使用 C601195；已记录的 JLC BOM/CPL 预览接受所观察到的文件，但下单前必须重新检查当前库存/装配状态以及首件的实际配合情况。
