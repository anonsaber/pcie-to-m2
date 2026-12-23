# JLCPCB Order Parameter Checklist & First-Article Bring-Up Criteria

**Order SSoT (2026-12-23)**: Only the native EasyEDA Pro redraw (`experiments/native-redraw/prototype/`) may be promoted and ordered as a native build **after all open audit blockers close**. `PCIe_to_M2_readonly_baseline/` is a **read-only reference baseline** (migrated from KiCad 10) and is **prohibited for native ordering**. First-article assembly route (**Route A panel SMT vs Route B single-board**) remains **OPEN** until `JLC04161H-3313` impedance and Route A panel coupon eligibility are verified (`J1` edge limits SMT rails; `J2` `C601195` 69-pad fine pitch is the primary Route B hand-soldering risk). **Do not include this file inside any CAM/DFM upload ZIP.** Page defaults, coupons, price, or lead time must never override electrical or mechanical constraints.

## EasyEDA Pro order entry

For this project, the owner requires a from-scratch native EasyEDA Pro redraw of both the schematic and PCB, followed by JLC China PCB order preparation through EasyEDA Pro `pcb_ManufactureData.getPcbOrderUrl()`. Do not represent the migrated production design as a native redraw. Use the intended PCB in an isolated, verified project copy, then open the returned URL in the browser. Wait for project readiness and schematic consistency, open the intended PCB, and independently run and examine native schematic and PCB DRC before calling the API. This API does not run DRC and automatically passes the editor order confirmation. Its successful return is not a design or manufacturing approval. Destroy the headless session in a `finally` block and run `python3 tools/audit_eprj3_hygiene.py --fix` after the session.

On 2026-12-23, this route recognized native redraw `f015a7e` as a 4-layer single board and allowed selection of the 2–4-layer ENIG EDA coupon. The website showed a CNY 50 discount and a CNY 10 optional quality-service charge. This was a preview only. It used single-board shipment and no impedance requirement. Coupon eligibility with the required `JLC04161H-3313` impedance setting or Route A panel is **NOT VERIFIED**. Prototype DFM, footprint and other audit findings remain open. No order or payment resulted from this test. The native EPRO/EPRO2 archives uploaded through the ordinary file-upload page were accepted for upload but that page reported parsing failure. Do not assume this establishes the parser's root cause. Do not relax manufacturing settings to obtain a coupon.

## 1. Domestic-Site Order Status

- **Cancelled first-article PCB order Y13 (2026-12-22)**: submitted for review and subsequently cancelled unpaid at the owner’s request. It had manual order confirmation. Uploaded `routeA-approvedbaseline.zip`, SHA-256 `e7855de6180cece34b6360828d7eb40b4935fa6105a386acb46476a67a79b89e`, from the approved `d1e590e` design. The order was quoted at CNY 301.28 before shipping and before any coupon. Order-site dimensions displayed 9.93 × 7.03 cm, rounded from the 99.3 × 70.25 mm panel. Confirm actual dimensions in the production proof.
- **Order-side settings**: five panels, four layers, customer panel data, one finished board per panel, 1.6 mm, TG135, outer 1 oz and inner 0.5 oz, `JLC04161H-3313`, free ±20% process control, green/white, ENIG 1 µin, no bevel, AOI plus flying probe, manual order and production-proof confirmation, SMT required. The four actual Gerber filenames were explicitly assigned to L1–L4. The preview estimate is not the final invoice.
- **Mask selection discrepancy**: the order page rejected the default tented-via selection for this four-layer order. `Via plugged with solder mask` was selected to let the form proceed. The same page states that via treatment for Gerber uploads follows the files, regardless of this field. This apparent conflict is **OPEN**. Obtain written CAM confirmation against the actual mask files before approving the proof, and do not assume the selected field preserves the intended mask.
- **Panel and remark limitation**: selecting customer panel data triggered a prompt about factory addition of tooling and MARKs. The order selected no additional tooling because the supplied strip already contains these features. The site nevertheless states that it may adjust SMT rails or MARKs, and its disclaimer says manufacturing parameters in remarks are invalid. The submitted remark is therefore a request, not enforceable proof. Confirm strip geometry, slots, mousebites, fiducials, finished height, and protection of J1 in the actual production proof. Do not approve a proof with unapproved changes.
- **Coupon**: a 2–4 layer ENIG EDA coupon was claimed and appears selectable. It was not applied. The published conditions require a PCB designed entirely in JLC EDA. This design has KiCad migration history, and the vendor has not clarified how that affects eligibility. On the replacement order, selecting this coupon for the uploaded Gerber returned `-27 (non-EDA design file)` and was rejected. Factory clarification of eligibility is **OPEN**. The rejection establishes only that the uploaded Gerber was not recognized as an EDA design file. It does not determine whether a native EasyEDA Pro project migrated from KiCad is eligible. Ask JLC to clarify both acceptable native upload format and migration eligibility. Do not erase provenance or claim eligibility without confirmation.
- **SMT order-side preview**: order Y13 was linked while PCB review was pending and subsequently cancelled. The BOM uploaded, but the server-side CPL upload did not persist and matching was not completed. The earlier separate JLC DFM preview matched 21 parts; it does not close the order-side BOM/CPL overlay gate. Resume only after the coordinate upload is accepted and verify all 21 placements, rotation, pads and paste. No SMT order has been submitted. The owner requested a replacement order with the coupon and combined shipping. The site disabled combined shipping in Y13, and the replacement Gerber was rejected for the EDA-only coupon. The replacement was not submitted.
- **Submission behavior**: the website rejected the original remark as containing special characters. A shorter Chinese remark without braces and inequality symbols was accepted. Its contents still require production-proof and CAM confirmation. One panel contains one board, so five panels were entered as five total small boards. SMT selection reset the separate stencil option. Manual confirmation prevents automatic deduction, and no payment has been made.
- Run the [Route A regression review](DFM_REVIEW.md) on the exact preview ZIP before relying on earlier evidence.
- **Current EasyEDA Route A preview (2026-12-21)**: DACT1 mask gap verified at 0.160 mm. Before release, confirm that CAM treats all 23 NPTH as non-plated and H6/H7 as SMT socket locating holes. The 92 ring and seven fixture flags remain visible. See [geometry and recheck evidence](../ENGINEERING_AUDIT.md).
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
  - **Historical order**: Unpaid test order `Y12` (¥281.16 excl. shipping, standard quality contract) was cancelled on `2026-12-12`. See Y13 above for the current status.
- **Domestic-Site Order Remark (Verbatim Paste String for JLCPCB CN)**:
  > `{按客户已拼版资料出货}【我文件中没有层压顺序，现在提供层压顺序】1. 仅允许在顶部32mm无铜工艺边内添加SMT定位孔和MARK点，严禁在底部J1金手指插入边任何位置添加工艺边、孔、MARK或连接桥；2. 成品有效区为下方99.3x38.5mm（保留底边键槽与小切角），请在距金手指底边38.5mm处（顶边向下31.75mm）加铣槽/邮票孔分离顶部工艺边，确保分板后成品高度<=38.5mm；3. 保持JLC04161H-3313层叠与L1-L4层序，不做金手指斜边，不得自动替换。`
- **Next Resubmission Sequence**: Generate and independently validate the intended Route A panel → obtain the order page through the EasyEDA Pro entry above and wait for full parse → lock L1–L4 mapping + parameters below → paste remark → upload `bom/jlc_preview_current/PCIe_to_M2_current_jlc_cpl_preview.csv` for Item #3 visual preview → obtain manual CAM proof and owner sign-off before payment or production release.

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
| Min Drill / Pad | `0.30 mm` drill / `0.60 mm` pad (`0.15 mm` annular ring) | Free tier; `23` NPTH drills × `4` copper layers trigger `92` `0 mm` annular-ring DFM items — never add copper pads to NPTH (`docs/NEGATIVE_RESULTS.md`) |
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
