# umax_contact_current_inquiry_2026-09-28.md — 索取 UMAXCONN 接触电阻与单针额定电流（**草稿，是否发出由项目负责人决定**）

- **To**：`info@umaxconn.com`、`umax@umaxconn.com`、**Eric Feng**（产品经理 / 产品应用经理）
- **Cc**：（可选）东莞宇成精密技术有限公司
- **电话**：4008-757-663（转 1）／`138 2326 6963`
- **日期**：2026-09-28
- **发送前请确认**收件人、电话是否仍有效（以上取自我方检索所得，未独立核实）。**是否发出由项目负责人决定。**
- **不发出也可用**：嘉立创 LCSC 工单渠道（料号 C601195，转达给同一厂商联系人；取证截图见本目录 `screenshots/lcsc_C601195_specs_67P.png`）；或电话 4008-757-663。

---

## 为什么需要这两个数

我们在为 M.2 转 PCIe 转接板选型贵司料号 **91302-42-067RDM**（4.2H / M-Key / 67 位 / 直角 SMD，LCSC C601195）。

我方产品页显示「**端子额定电流 (A max) = 0.5**」。但选型系统中**按端子类别分类的额定电流字段为空**，且产品页所链接的 PDF 为**栅格化图纸（无文本层）**，我们读不到任何电气数值。

因此**接触电阻**与**单针额定的确切含义**是我们无法自行取得、但直接决定该料号能否用于 3 A 设计的两个数。

---

## 索取的三项信息

**① 接触电阻（关键）** —— 该料号单触点直流接触电阻的**典型值与最大值**，单位 mΩ，及测量条件（测试电流、温度）。

**② 单针额定电流的确切含义** —— 产品页「端子额定电流 (A max) = 0.5」是：
   - (a) 每个触点的最大额定电流（即任一针不得超过 0.5 A）？还是
   - (b) 整件连接器的单点额定（即允许集中在某一针上）？还是
   - (c) 内部按电源针/信号针分类的额定值不同（若如此，请告知电源针的数值）？
   该料号是否存在 ≥ 1.0 A/针 的内部或可购料号（机械尺寸兼容 4.2H M-Key 直角 SMD）？

**③ 一份带文本层的电气规格 datasheet PDF** —— 现链接的 PDF 为图像，我们只能按厂商声明值使用其中的数值，无法引用具体条款。

**附带确认**：工作温度 −40 ~ 80 °C 是针对**插座本体最高温度**还是单触点温度？

---

## 使用场景（供贵司评估适用性）

本板将 3 A 的 +3.3 V 电流从单点馈入该插座的 9 根电源针。9 针共 0.5 × 9 = 4.5 A，3 A 占总量 67%。

因 9 针串在同一条 0.8 mm 宽的主铜条上（**串联主总线**），分流并不均匀——按节点压降法计算，**最远端针的电流约为最近端针的 40 倍**。因此**单针峰值**而非总量决定了是否触及额定值，而单针峰值又取决于贵司料号的接触电阻。

这是我们要向项目负责人报告的核心不确定点。

---

# English version

**Subject**: Inquiry — contact resistance and per-contact current rating, part 91302-42-067RDM

Dear UMAXCONN team (attn. Eric Feng),

We are designing a PCIe-to-M.2 adapter board and have selected your part **91302-42-067RDM** (4.2H, M-Key, 67 position, right-angle SMD).

Our product page lists **"terminal rated current (A max) = 0.5"**. However, the per-terminal-category rated field in your product-selection system is empty, and the PDF linked from the product page is a **rasterized drawing with no text layer**, so we cannot cite any electrical specification from it.

Could you please confirm three items?

**① Contact resistance (the key one)** — the typical and maximum DC contact resistance of a single contact for this part, in mΩ, including test conditions (test current, temperature).

**② Exact meaning of the per-pin rating** — is the published "terminal rated current (A max) = 0.5"
   (a) a per-contact maximum (no single pin may exceed 0.5 A),
   (b) a single-point rating for the whole connector (current may be concentrated on one pin), or
   (c) different internally for power vs. signal pins (if so, please give the power-pin value)?

Is there any 4.2H M-Key right-angle SMD part in your range with a per-pin rating ≥ 1.0 A?

**③ An electrical-specification datasheet PDF with a text layer** — we are currently able only to treat the published values as vendor-stated figures, since the linked PDF is an image and we cannot quote a specific clause from it.

**Also please confirm**: is the operating temperature range −40 to 80 °C specified for the **maximum socket-body temperature**, or for an individual contact?

**Our application**: the board feeds 3 A of +3.3 V into 9 power pins of this socket from a single point. The nine pins share a 0.8 mm wide trunk (a **series busbar**, not parallel branches), so the current splits unevenly — nodal analysis puts the farthest pin at roughly 40× the current of the nearest one. The per-pin peak, not the total, is what determines whether the rating is reached, and the per-pin peak depends on your part's contact resistance.

Any information you can provide is appreciated. Thank you.

---

## 我方已自行查明的（供收件人快速定位上下文，我方立场）

| 项 | 我方结论 |
|---|---|
| 端子额定电流 0.5 A | 官方产品页字段值，经 4 个独立通道（英文页/中文页/浏览器渲染/DOM 转储/后端 JSON）确认；**厂商声明值，未经独立测试验证** |
| 字段归属层级 | 后端 JSON 中该字段为 `RatedCurrent`，位于**整件产品对象**，不在端子/针脚层级 |
| 按端子类别分类的字段 | `TerminalRated` 在 **M.2 NGFF 类目 75 个料号逐行取回（75/75 全覆盖）中全部为空**（空 75 / 非空 0，完整枚举而非抽样） |
| M.2 NGFF 类目额定分档 | **0.5 A → 72 款；1.0 A → 3 款（`M.25055-1A-RDM` / `M.25055-1A-RCM` / `M.25055-1A-R2M`，`ProductLine` 均为 `M.25055`，5.5 mm 高封装，与本项目 **4.2 mm 高（4.2H）** 机械不兼容）**；0.75/1.1/1.5/3/6/9 A → 「暂无记录」。72 + 3 = 75，穷尽整个类目 |
| 结论 | 官网无更高单针额定；**不存在 ≥ 1.0 A 的机械互换替代品** |
| 接触电阻 | 全渠道未找到；选型系统端子额定字段为空 |

## 我方电流模型（节点法，供贵司比对）

触点电阻 0 mΩ（纯铜，最坏情形）→ 峰值单针 **1.0208 A**；20 mΩ → 0.6433 A；30 mΩ（内部工程估计，无厂商来源）→ **0.5804 A**；40 mΩ → 0.5389 A；50 mΩ → 0.5094 A。**触及 0.5 A 的交叉点在触点电阻 53.952 mΩ。**
上限（**仅在触点电阻 r_c = 0 mΩ 的边界条件下成立，不可推广**）：最优馈入阻抗（R = 1.895 mΩ）下，9 针 3.0 A 峰值单针仍 0.4974 A（99.5 %）。即 r_c → 0 时布线无法自救；但 r_c ≥ 18.32 mΩ 时本设计已达标。

**（2026-09-28 更新）** 我方已据此完成改版（In1.Cu 端侧第二馈入），同一模型下交叉点收窄至 **18.32 mΩ**，r_c = 30 mΩ 时峰值单针降至 0.4561 A（91.2 %）、超标针 0 根。**因此本次索取的重点从「≥40 mΩ 即可成立」变为「实测触点电阻是否会低于 18.32 mΩ」**——请贵司一并给出新插座的接触电阻下限（新件、未老化状态的最小值），而非仅典型值与极限值。

## 决策树（拿到 ① 之后）

（**勘误 2026-09-29**：下表原按整改前 V0 单点馈入的交叉点 53.952 mΩ 编写，阈值为 40 / 25 mΩ，
并把「改版重布」列为低触点电阻的对策。整改落地后交叉点为 **18.32 mΩ**，下表已重写；
「改版重布」一项也需修正——双馈入已实现，低触点电阻工况下继续加宽馈入铜**没有用**，
唯一有效的布线对策是**第三喂入点**（见下）。）

| 触点电阻 | 峰值单针（3 A） | 结论 |
|---|---|---|
| ≥ 18.32 mΩ | ≤ 0.5000 A | **本项目 3 A 设计成立**，无需改板。内部假设区间 30–120 mΩ 全落在此行 |
| 10 – 18.32 mΩ | 0.5581 – 0.5000 A | 边界。两种对策：限定持续负载 ≤ 2.5 A；或加第三喂入点（脊线中部，复算 0.3618 A / 72.4 %） |
| < 10 mΩ | ≥ 0.5581 A | 加第三喂入点可解（复算 0.3618 A）；否则须限负载 ≤ 2.5 A |

**为什么「加宽馈入铜」不是低触点电阻的对策**：r_c = 30 mΩ 时馈入阻抗的理论最优是
4.05 mΩ（0.3622 A），但本走廊几何只能做到 10.268 mΩ（主干放到 DRC 上限的 2.5 倍、
即 4.0 mm 时），对应 0.4155 A——只多 8.1 个百分点。**真正有效的是第三喂入点**
（最优馈入阻抗 4.0 mΩ → 0.3451 A / 69.0 %），但脊线中部的铜皮空间目前不存在，
且该点位于 M.2 插座中段下方，加不上。所以低触点电阻工况的可行解实际只有限负载。

**为什么与板框外形无关**：板框已在 99.3×38 mm 上限，M.2 插座外形由模组决定；
改板框既不增加可用铜皮面积，也不改变 9 针脊线的节点拓扑。r_c = 0 时峰值的下界
0.4974 A 由脊线节点拓扑本身决定，不是由铜面积决定。

## 未发出的说明

未发出。是否发出由项目负责人决定。
