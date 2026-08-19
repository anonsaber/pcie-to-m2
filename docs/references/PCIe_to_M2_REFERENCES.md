# PCIe 转 M.2 参考矩阵

外部数据手册、标准和制造参考资料。

## 1. 机械与连接器参考

| 主题 | 参考资料 | 备注 |
| --- | --- | --- |
| M.2 插座 J2 | JLCPCB `C601195` / UMAX `91302-42-067RDM`：https://jlcpcb.com/partdetail/UMAX-91302_42067RDM/C601195 | 已放置在 PCB 上；4.2 mm、67P、M-key。锁定前确认 JLC BOM/CPL 接受情况。 |
| M.2 插座图纸 | `datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf` | 确认 UMAX 91302-42、4.2 mm、67 个触点和 M 键标识（key-ID M）。 |
| M.2 插座几何参考 | TE `1-2199230-5` / LCSC `C590854`：https://www.lcsc.com/product-detail/C590854.html | 仅作为原始几何参考。 |
| M.2 TE 图纸 | `datasheets/te/TE_2199230_customer_drawing_sparkfun.pdf` | 次级交叉核对。 |
| PCIe M.2 标准 | https://pcisig.com/specification-overview/pci-express-m2 | 标准概览。 |
| M.2 引脚说明 | congatec AN43：https://www.congatec.com/fileadmin/user_upload/Documents/Application_Notes/AN43_M.2_Pinout_Descriptions_and_Reference_Designs.pdf | 公开引脚定义（pinout）参考。 |
| 载板先例 | OCP PCIe M.2：https://www.opencompute.org/documents/facebook-microsoft-pcie-m2-carrier-card | 仅为先例，不是复制目标。 |
| KiCad PCB-edge 库 | https://kicad.github.io/footprints/Connector_PCBEdge.html | 标准 PCIe 板边封装（edge footprint）参考。 |

## 2. 电源参考

| 主题 | 参考资料 | 备注 |
| --- | --- | --- |
| 降压 IC 数据手册 | `datasheets/richtek/RT8296A_DS8296A-07.pdf` | Richtek 关于引脚定义（pinout）、3.3 V 参考参数、布局和热行为的主要来源。 |
| 降压 IC JLCPCB | `C259730`：https://jlcpcb.com/partdetail/RichtekTech-RT8296AHZSP/C259730 | 在线 BOM 预览后选定的现货 U1。 |
| 电感 L1 | `C3002639` / CKST0603-10uH/M：https://jlcpcb.com/partdetail/Cenker-CKST0603_10uHM/C3002639 | 10 uH、4 A/5 A、68 mΩ。 |
| 输入电容 CIN1/2 | `C5449000` / 10 uF 50 V 1206 X7R：https://www.lcsc.com/product-detail/C5449000.html | 验证直流偏压（DC bias）。 |
| 输出电容 COUT1/2 | `C76637` / TDK 22 uF 16 V 0805 X5R | 在线 JLC Standard-PCBA 预览已接受；验证有效电容值。 |
| 自举电容（Bootstrap） | `C282519` / CCTC 100 nF 50 V 0603 X7R | `CBOOT1`；遵循 RT8296A 3.3 V 应用电路。 |
| 软启动电容（Soft-start） | `C282519` / CCTC 100 nF 50 V 0603 X7R | `CSS1`；在线 JLC Standard-PCBA 预览已接受。 |
| 补偿电容（Compensation） | `C1613` / 3.3 nF 50 V 0603 X7R：https://jlcpcb.com/partdetail/1965-CL10B332KB8NNNC/C1613 | `CCOMP1`。 |
| MT7916 电源参考 | AsiaRF AW7916-AED：https://asiarf.com/product/wi-fi-6e-m-2-ae-key-module-mt7916-aw7916-aed/ | 最大约 9 W，建议 3 A，最小 2.5 A。AE-key 参考，不是用户确认的 M-key 卡。 |

## 3. 制造参考

| 主题 | 参考资料 | 备注 |
| --- | --- | --- |
| JLCPCB PCB 能力 | https://jlcpcb.com/capabilities/pcb-capabilities | 下单前重新核查。 |
| JLCPCB 装配 | https://jlcpcb.com/capabilities/pcb-assembly-capabilities | PCBA 类别检查。 |
| JLCPCB 金手指 | https://jlcpcb.com/help/article/jlcpcb-gold-fingers | ENIG/倒角要求。 |
| JLCPCB 硬金（hard gold） | https://jlcpcb.com/blog/hard-gold-pcb-finish | 硬金与 ENIG 的比较。 |
| 嘉立创官网 | https://www.jlc.com/ | 国内站入口；用于确认 PCB 智造、SMT 和官方服务入口，不代表具体订单已获批准。 |
| 嘉立创国内 SMT 元件库 | https://www.jlc-smt.com/lcsc/index | 页面标注“仅用于嘉立创 SMT 焊接”；提供器件搜索、BOM 备料和申请可贴器件入口。库存、扩展库和费用仍需登录订单页确认。 |
| JLCPCB 官方 PCB 能力页 | https://jlcpcb.com/capabilities/pcb-capabilities | 官方公开能力页；截至 2026-08-19 访问，用于层数、阻抗和板材能力参考。 |
| JLCPCB 官方 PCBA 能力页 | https://jlcpcb.com/capabilities/pcb-assembly-capabilities | 官方公开能力页；截至 2026-08-19 访问，用于 Economic/Standard PCBA 差异参考。 |
| JLCPCB 官方阻抗页面 | https://jlcpcb.com/impedance | 官方层叠和阻抗计算参考；最终订单参数仍需重新确认。 |

## 4. 当前解读

- 完整 PCIe Gen3 x4 转 M-key 设计。
- 对于预期的 MT7916 方向，RT8296AHZSP / C259730 / 3 A 是合理的首个原型电源设计，但不是通用电源轨方案。
- MT7916 模块是兼容性目标；生产信心取决于确切的卡引脚定义（pinout）和热行为。
- J1 为 x8 机械（mechanical）/ x4 有效（active）；JLCPCB 是否接受取决于 Gerber/JLCDFM 审查和板尺寸/倒角规则。
- J2 使用 C601195；已记录的 JLC BOM/CPL 预览接受所观察到的文件，但下单前必须重新检查当前库存/装配状态以及首件的实际配合情况。
