# announce —— 设计声明包

本文件夹存放**设计声明**。

- 每份声明表达**设计者的原始设计意图**；设计成果必须遵守这些声明。
- 同时作为**第三方独立审查的背景信息**：某些设计可能比较特殊，声明用于说明设计意图，**防止审查者过度思考**、把有意的设计当作疏漏。
- 每份声明只做最小化描述，不附证据、不引用内部文件、不展开细节。
- 声明按编号递增（`01-`、`02-`……），随需要增补。

## 声明清单

| 编号 | 文件 | 主题 |
|---|---|---|
| 01 | [01-device-nature.md](01-device-nature.md) | 设备性质与电气/机械形态 |
| 02 | [02-default-installation.md](02-default-installation.md) | 默认安装规格（2260） |
| 03 | [03-no-protocol-conversion.md](03-no-protocol-conversion.md) | 无协议转换（不支持 SATA 盘） |
| 04 | [04-power-budget.md](04-power-budget.md) | 供电预算与目标设备（3.3 V / 持续取电 ≤ 3 A；电压余量受多因素综合影响，首板实测确认） |
| 05 | [05-intended-use.md](05-intended-use.md) | 设计定位与使用环境（homelab，非数据中心级耐用性） |
