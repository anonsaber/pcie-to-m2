# J2 凸台底边裁剪操作手册（Edge.Cuts 调整 Playbook）

> **归档状态：一次性机械调整已完成。** 当前权威外形为正式 PCB 与 `SPEC-PCIE-to-M.2.dxf` 中已经双向校验的 99.3 x 38 mm 外形；不得直接按本文历史坐标重新修改当前板框。

> 用途：未来需要把 J2 下方凸台底边（当前 y=33，commit 9d66afa）改到其它位置时，把本文当作提示词/操作手册直接交给 AI 助手执行。
> 仅适用于本仓库（pcie-to-m2），不要跨项目复用。

## 目标几何

J2 下方凸台（x 8.35–44.35）的底边从主板上边缘 y=28 向下延伸，底边当前在 **y=33**，两侧 0.5mm 圆角。
设目标底边为 **X**（如 y=32），需修改 `PCIe_to_M2.kicad_pcb` 中 Edge.Cuts 的 5 处坐标（把 X 代入）：

| # | 图元 | 当前 (X=33) | 公式（以 X 替换） |
|---|------|-------------|-------------------|
| 1 | 左竖边 | `(start 8.349976 32.5)` / `(end 8.349976 28)` | start y = **X-0.5**，end 28 不变 |
| 2 | 左圆角弧 | `(start 8.849976 33)` `(mid 8.496423 32.853553)` `(end 8.349976 32.5)` | start y = **X**，mid y = **X-0.146447**，end y = **X-0.5** |
| 3 | 底边 | `(start 43.849976 33)` `(end 8.849976 33)` | 两端 y = **X** |
| 4 | 右竖边 | `(start 44.349976 27.075)` / `(end 44.349976 32.5)` | end y = **X-0.5**，start 27.075 不变 |
| 5 | 右圆角弧 | `(start 44.349976 32.5)` `(mid 44.203529 32.853553)` `(end 43.849976 33)` | start y = **X-0.5**，mid y = **X-0.146447**，end y = **X** |

**余量约束（关键）**：凸台内最低铜 = 过孔 (36, 31.3)，铜底 y=31.6。
新板边到铜的间隙 = X − 31.6：y=32 → 0.4mm（≥JLC 0.3mm 下限，偏紧）；y=32.5 → 0.9mm；y=33 → 1.4mm。
**X 最小可取 ≈31.9，建议 ≥32。**

## 执行步骤（Linux 环境）

```bash
cd /home/okabe/Repo/pcie-to-m2
# 0. 改 5 处坐标（按上表），工作树先确认干净
git status --short

# 1. 重铺铜皮并保存
python3 - <<'EOF'
import pcbnew
b = pcbnew.LoadBoard("PCIe_to_M2.kicad_pcb")
pcbnew.ZONE_FILLER(b).Fill(list(b.Zones()))
b.Save("PCIe_to_M2.kicad_pcb")
EOF

# 2. DRC（应为 0 violations / 0 unconnected）
/usr/bin/kicad-cli pcb drc --severity-all --exit-code-violations \
  --output artifacts/drc_report.rpt PCIe_to_M2.kicad_pcb

# 3. 重导出 SPEC-PCIE-to-M.2.dxf + 双向校验
#    Linux 使用系统 pcbnew：
PCIE_M2_KICAD_PYTHON=1 python3 tools/export_mechanical_dxf.py
PCIE_M2_KICAD_PYTHON=1 python3 tools/verify_outline_sync.py
#    macOS 可直接运行上述脚本，它们会自动切换到 KiCad 自带 Python。
#    禁止为了运行而临时删改脚本前导代码。

# 4. 提交推送
git add PCIe_to_M2.kicad_pcb SPEC-PCIE-to-M.2.dxf
git commit -m "pcb: 凸台底边改为 y=<X> (上移<35-X>mm)"
git push origin main

# 5. 重建并重新上传配套产物（板框一变它们全部过期）：
#    a) LCEDA 导入 zip：zip 四个根文件 + libraries/*.pretty → artifacts/PCIe_to_M2_LCEDA_IMPORT_<date>.zip
#    b) 制造预览：artifacts/run/ 下的补丁副本（KICAD_CLI=/usr/bin/kicad-cli、ROOT 指向 repo 根），
#       运行环境 PCIE_M2_KICAD_PYTHON=1 PCIE_M2_KICAD_CLI=/usr/bin/kicad-cli
#    c) Gitea 上传（owner 级 generic 包，Content-Type: application/octet-stream）：
#      - pcie-to-m2-lceda-import/<date>/PCIe_to_M2_LCEDA_IMPORT_<date>.zip
#      - pcie-to-m2-manufacturing-preview/<date>/{GERBER zip,DFM zip,MANIFEST.json}
```

## 历史版本

| 日期 | 底边 | 裁剪量 | 最低铜间隙 | commit |
|------|------|--------|-----------|--------|
| 2026-09-05 | y=35→32 | ≈106mm² | 0.4mm | b5f5625 |
| 2026-09-05 | y=32→33（回调） | ≈72mm² | 1.4mm | 9d66afa |
