# UMAX 矢量推荐 land pattern 索取稿（英文）— 待项目负责人决定是否/何时发出

> **状态：归档（不再发出）。** 2026-09-14 本项以原厂双源证据（官方图纸 sheet2 像素量线 + EasyEDA 机器可读封装）闭合并由项目负责人裁决按原厂推荐旋转 90°（commit 4d1cb21），后备索取渠道不再启用；本稿**归档保留**，如日后需复核（例如姊妹型号 `91302-32-067RDM` 的 land pattern）可直接取用。不代发。
> 依据调研：`extracts/official_umax_source_info.txt`（原厂官网仅提供栅格 2D 图纸 + 连接器本体 STEP，无矢量 land pattern 可下载）。

---

## 一、发送信息（建议）

| 项 | 内容 |
|---|---|
| To | info@umaxconn.com |
| Cc（建议） | umax@umaxconn.com；产品应用经理 Eric Feng（如需，手机渠道 138 2326 6963 请由负责人确认后使用） |
| 备用渠道 | LCSC（立创商城）客服工单，料号 `C601195`，请求「原厂推荐 PCB land pattern 矢量资料」；可作为料号↔原厂的转发通道 |
| 附件（建议附上） | ① 本工程端固定焊盘实测图（可截自 `libraries/Production.pretty/UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195.kicad_mod`）；② 原厂图纸 sheet 2 端区局部放大 `screenshots/umax_sheet2_right_end_pad_crop_3x.png` |

---

## 二、邮件正文（英文，可直接用）

**Subject:** Request for recommended PCB land pattern (vector: DXF/DWG/STEP/vector PDF) — 91302-42-067RDM (M.2 NGFF M-Key, 4.2H)

Dear UMAX Sales / Technical Support,

We are designing this connector into a production PCB and need to verify our PCB footprint against your **official recommended land pattern**.

**Parts involved**
- Our ordered part: **91302-42-067RDM** (M.2 NGFF, M Keying Code, 4.2H, 67 position, 0.5 mm centerline, right-angle SMD).
- We understand the vendor/CAD library package for the same family is named after **91302-32-067RDM**; please confirm the correct recommended land pattern for **91302-42-067RDM**.

**What we already have**
- Your 2D drawing PDF (from your website, `C-91302-42 Rev_C (4.2H)`), which is a **raster image** — we cannot read exact pad geometry from it as vector data.
- Your 3D STEP model, which contains only the **connector body** (no PCB land pattern geometry).

**What we need (one of the following, vector/editable preferred)**
1. The **recommended PCB land pattern drawing in vector format**: DWG/DXF, or a vector (non-raster) PDF;
2. Or an explicit **land pattern STEP / 3D model** that includes the recommended PCB pads;
3. Or, as a minimum, a clear dimensioned statement of the **solder-tail / end-fixing pad** geometry: length × width, its center coordinates, and the direction of its long edge relative to the connector long axis.

**Specific question we need to resolve**
In your drawing Sheet 2 (recommended PCB layout), the **end-fixing pad** appears as a rectangle of about **1.20 mm along the connector long axis × 2.75 mm along the width axis**, centered near **(±10.35, −3.00) mm**.
Our own footprint currently has the same pad dimensions but rotated by **90°** — i.e. **2.75 mm along the long axis × 1.20 mm along the width axis**, same center.
We need your confirmation of the **correct orientation** so we can finalize the PCB for mass production.

**Purpose**
Production PCB design verification (footprint sign-off) before board release. This is not a defect claim; we simply need the authoritative vector land pattern to close our internal check.

Could you please share the vector land pattern, or point us to the correct contact/person who can?

Thank you very much for your help.

Best regards,
<br>（署名：项目负责人填写）

---

## 三、工单/简版正文（若走 LCSC 或在线工单）

> 料号 C601195（UMAX 91302-42-067RDM，M.2 NGFF M-Key 4.2H）。
> 请协助向原厂索取该料号**推荐 PCB land pattern 矢量资料**（DXF/DWG/矢量 PDF 或含焊盘的 STEP）。
> 需要重点确认：**端固定焊盘（焊尾）矩形长边方向**——原厂图纸 sheet 2 量测为「1.20 mm 沿连接器长轴 × 2.75 mm 沿宽轴」，本工程封装为旋转 90°（2.75 沿长轴 × 1.20 沿宽轴），中心 (±10.35, −3.00) 一致。
> 用途：量产 PCB 封装校核。

---

## 四、发出后如何并入正式记录

1. 若拿到矢量 land pattern → 直接与 A/B/C 三方比对，结论补进
   `J2_end_pad_land_pattern_check.md` §3 对照表，并把 OPEN_ITEMS 该项状态改为「已裁决」。
2. 若原厂确认「方向应为宽轴」→ 按 `OPEN_ITEMS.md` 备忘评估把端焊盘旋转 90°（1.20 长 × 2.75 宽，中心不变）。
3. 若原厂书面确认**现设计方向亦可**（如焊尾外伸留铜）→ 按证据写入文档，关闭项，且不再作为未决项悬挂。
4. 若长期无回复 → 该项保持「未决」，继续悬挂，不写「误报/豁免/放行」。
