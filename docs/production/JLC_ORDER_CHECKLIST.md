# JLCPCB Order Parameter Checklist & First-Article Bring-Up Criteria

Align every JLCPCB order-page field with the formal PCB (`PCIe_to_M2/pcb/PCIe_to_M2.epcb2`) before submission. **Do not include this file inside any CAM/DFM upload ZIP.** Page defaults, coupons, price, or lead time must never override electrical or mechanical constraints.

## 1. Current Domestic-Site Draft Baseline (`2026-12-12`, No Active Order)

- **DFM Baseline**: `DFMP2611090679` (`2026-11-09`) on `99.3 × 70.0 mm` top-edge panel — `0` PCB DFM hazards (PCB warnings remain), `0` SMT DFM hazards/warnings, `21/21` BOM/CPL matched.
- **Route A Live Verification (`2026-12-12`)**:
  - 5 pcs, 4-layer FR-4, `1.6 mm`, `1 oz` outer / `0.5 oz` inner, `JLC04161H-3313`, free `+/-20%` impedance control, green mask, white silk, ENIG `1 µin`, no thickness bevel, AOI + flying probe.
  - SMT BOM check (5 pcs, Top only): `14/14` C-numbers and `21/21` refs matched (`7` Basic + `7` Extended). Selecting SMT automatically cancels standalone stencil. Owner directive: temporary stockouts (`C3002649`/`C76637` consignment or `C601195` order-in) do **not** trigger part substitution.
  - **L1–L4 Layer Mapping** (explicitly saved in order dialog; never use "I am a buyer / unclear"):
    - `L1 (Top)` → `panel-F_Cu.gbr` (single-board Route B: `PCIe_to_M2-F_Cu.gbr`)
    - `L2 (Inner 1)` → `panel-In1_Cu.gbr` (`PCIe_to_M2-In1_Cu.gbr`)
    - `L3 (Inner 2)` → `panel-In2_Cu.gbr` (`PCIe_to_M2-In2_Cu.gbr`)
    - `L4 (Bottom)` → `panel-B_Cu.gbr` (`PCIe_to_M2-B_Cu.gbr`)
  - **Production-File Confirmation**: Set to **Required (manual CAM confirmation, ¥3.00)** so the factory cannot silently alter process rails or depaneling lines.
  - **Order Status**: Unpaid test order `Y12` (¥281.16 excl. shipping, standard quality contract) was cancelled on `2026-12-12`. **No active order or payment exists.**
- **Domestic-Site Order Remark (Verbatim Paste String for JLCPCB CN)**:
  > `{按客户已拼版资料出货}【我文件中没有层压顺序，现在提供层压顺序】1. 仅允许在顶部32mm无铜工艺边内添加SMT定位孔和MARK点，严禁在底部J1金手指插入边任何位置添加工艺边、孔、MARK或连接桥；2. 成品有效区为下方99.3x38.5mm（保留底边键槽与小切角），请在距金手指底边38.5mm处（顶边向下31.75mm）加铣槽/邮票孔分离顶部工艺边，确保分板后成品高度<=38.5mm；3. 保持JLC04161H-3313层叠与L1-L4层序，不做金手指斜边，不得自动替换。`
- **Next Resubmission Sequence**: Upload latest CI Route A panel ZIP (`fabrication/jlcdfm_preview_*_panel/`) → wait for full Gerber parse → lock L1–L4 mapping + parameters below → paste remark → upload `bom/jlc_preview_current/PCIe_to_M2_current_jlc_cpl_preview.csv` for Item #3 visual preview → pause at final confirmation for owner sign-off.

## 2. Locked PCB Parameters

| Parameter | Required Setting | Constraint / Note |
| --- | --- | --- |
| Material / Layers | FR-4 TG135, 4-layer (`TG135`) | Mandatory |
| Dimensions | Route A: `99.3 × 70.25 mm` panel (finished `<= 38.5 mm`); Route B: `99.3 × 38.25 mm` single | Never allow V-cut or bottom-edge rails |
| Quantity | `5` pcs | Standard prototype lot |
| Nominal Thickness | `1.6 mm` | Actual `JLC04161H-3313` press thickness `~1.5642 mm +/-10%` |
| Copper Weight | `1 oz` outer / `0.5 oz` inner | Locked to `85 Ω` geometry |
| Stackup | **`JLC04161H-3313`** (only allowed) | Reject `1080` (no free proto), `7628` (`0.2896 mm` trace — full redesign), paid `3313A/7628A`, or "No requirement" |
| Impedance Control | Nominal `85 Ω`, free `+/-20%` tier | Never revert to "No requirement"; do not claim `68–102 Ω` as vendor guarantee without order confirmation |
| Mask / Silk / Finish | Green mask, white silk, ENIG `1 µin` | Low insertion count soft gold (not hard gold); via tenting follows Gerber |
| Min Drill / Pad | `0.30 mm` drill / `0.40–0.45 mm` annular | Free tier |
| Gold-Finger Bevel | **None** (`No`) | Owner first-article decision (`2026-09-09`): top-view corner chamfers kept, no thickness bevel; screen edge thickness `1.44–1.70 mm`, inspect burrs, slow straight insertion; do not claim CEM compliance |
| Outline Tolerance / Test | Standard routing `+/-0.2 mm`, AOI + flying probe | IPC Class 2; no on-board order number/barcode |
| Production Proof / Confirmation | Manual order confirm + manual CAM production-proof confirm | Required for Route A panel |

## 3. First-Article Hardware Bring-Up Criteria (Mandatory Before Release)

None of the criteria below are verified until physical boards arrive. Keep `announce/04-power-budget.md` tightened until all four pass.

### 3.1 J2 / SSD `3.3 V` Voltage & Ripple
- **Condition**: `25 ± 5 °C` ambient, `+12 V` input, `3 A` sustained load across J2 `3.3 V` rail.
- **Pass**: Terminal voltage `>= 3.135 V` (`-5%` NVMe floor); AC-coupled ripple (`>= 10 MHz` BW) `< 50 mV pk-pk`.
- **Fail Action**: Evaluate `0.1%` `RFB1/RFB2` or layout/decoupling revision.

### 3.2 `U1` / `L1` Thermal Steady-State
- **Condition**: Current-limited bring-up (`0.1 A` initial) → no-load `5 min` → `3 A` sustained until thermal steady state (`25 ± 5 °C` ambient).
- **Pass**: `U1` case `<= 60 °C` and `L1` case `<= 60 °C`.
- **Fail Action**: Add thermal vias, wider copper pour, or heatsink pad and re-verify.

### 3.3 J2 Per-Pin Current Sharing & Contact Temperature Rise
- **Context**: UMAX `91302-42-067RDM` rates `0.5 A/pin` (`4.5 A` across 9 pins), operating temp `-40..80 °C`, with unpublished contact resistance `r_c`. Dual-feed `In1.Cu` `1.6 mm` trunk + `F.Cu` tie models peak `~0.456 A` at `r_c = 30 mΩ`, crossover `r_c = 18.32–18.36 mΩ`, and model uncertainty band `18.32–27.87 mΩ`. PCI-SIG M.2 Socket 3 spec budgets `2.5 A`; owner accepted `3.0 A` target subject to first-article verification.
- **Condition**: Target M.2 card (or `3 A` constant-current load) to thermal steady state (`25 ± 5 °C` ambient).
- **Pass**:
  - Copper temp rise at both J2 feed points `<= 20 °C`;
  - J2 housing max surface temp `<= 70 °C` (`10 °C` margin below `80 °C` hard limit);
  - No isolated local hotspot (`> 10 °C` above adjacent housing);
  - Source-to-far-pin `3.3 V` drop `<= 80 mV`;
  - Inferred `r_c >= 18.32 mΩ` (if `r_c < 18.32 mΩ`, **hard-derate continuous load to `<= 2.5 A`** or respin).
- **Fail Action**: Measure per-pin current with a 9-channel shunt fixture to locate overloaded pins and respin.

### 3.4 `CIN` / `COUT` Case Temp & Capacitance Drift
- **Context**: `L1 = 6.8 µH` (`CKST0605-6.8uH/M`, `Isat = 7.0 A`, `ILpeak = 3.52 A`) yields `1.04 A` inductor ripple (`0.149 A/cap` on `COUT1/COUT2`, `0.680 A/cap` on `CIN1/CIN2`). MLCC datasheets omit ripple-fatigue ratings, so bench verification is required.
- **Condition**: `25 ± 5 °C` ambient, `+12 V` input, `3 A` load for `30 min`; measure `1 kHz` LCR capacitance before (`T0`) and after.
- **Pass**: Each of `CIN1/CIN2/COUT1/COUT2` case temp `<= 65 °C`; capacitance drift `<= 15%` from `T0`.
- **Fail Action**: Derate via larger package, additional parallel caps, or spread layout.
