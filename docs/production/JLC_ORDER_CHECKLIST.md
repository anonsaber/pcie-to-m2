# JLCPCB Order Parameter Checklist & First-Article Bring-Up Criteria

## Route B minimal silkscreen preview (2026-12-25)

Use `python3 tools/lceda_verify.py --check-drills --minimal-silk --export-gerber /tmp/route-b-minimal.zip` for this preview. EasyEDA Pro omits library outlines from this export. Board graphics identify U1 pin 1 (dot), DACT1 cathode (bar) and J2 pin 1 (chevron). Component designators remain in the assembly data. The default export and native one-click order do not receive this object selection. Do not reuse the previous checkout or assume the EDA coupon applies to a separate Gerber upload.

JLC China PCB DFM on the ENIG preview (SHA-256 `e10e42b40d9284853f631285d2b6a0dbd5f30a4365bd6db7f42c7b6cf4339cf7`) displayed zero silk-to-pad, silk-to-hole and silk-width findings. The eight zero rings correspond to H4 and H5 on four layers. CI requires `--allow-h4-h5-npth-zero-ring` for those two unplated mounting holes. The online report retains the eight flags and 192 ring warnings. This review does not establish factory acceptance.

**Order SSoT (2026-12-23)**: Only the native EasyEDA Pro redraw (`PCIe_to_M2_native/`) may be promoted and ordered as a native build **after all open audit blockers close**. `unsupport-legacy/PCIe_to_M2_readonly_baseline/` is an **unmaintained archive** (migrated from KiCad 10) and is **prohibited for native ordering**. Standard order stackup is `JLC04161H-3313` with free `+/-20%` impedance control. The owner has prior successful use of this pair, and JLC approved Route B order `Y14` with the pair and EDA coupon; no vendor clarification is required to use this established order standard. Route A customer-panel coupon eligibility remains **OPEN** because the published coupon scope is single-board shipment (`J1` edge limits SMT rails; `J2` `C601195` 69-pad fine pitch is the primary Route B hand-soldering risk). **Do not include this file inside any CAM/DFM upload ZIP.** Page defaults, coupons, price, or lead time must never override electrical or mechanical constraints.

## EasyEDA Pro order entry

For this project, the owner requires a from-scratch native EasyEDA Pro redraw of both the schematic and PCB, followed by JLC China PCB order preparation through EasyEDA Pro `pcb_ManufactureData.getPcbOrderUrl()`. Do not represent the migrated production design as a native redraw. Use the intended PCB in an isolated, verified project copy, then open the returned URL in the browser. Wait for project readiness and schematic consistency, open the intended PCB, and independently run and examine native schematic and PCB DRC before calling the API. This API does not run DRC and automatically passes the editor order confirmation. Its successful return is not a design or manufacturing approval. Destroy the headless session in a `finally` block and run `python3 tools/audit_eprj3_hygiene.py --allow-native-lceda-raw-format` after the session.

On 2026-12-23, native redraw `f015a7e` and the current native project were accepted by the checkout with the 2–4-layer ENIG EDA coupon and the locked `JLC04161H-3313` / free `+/-20%` impedance setting. The coupon was applied and the site displayed “PCB free.” The owner confirms prior use of this same stackup/tolerance pair; the submitted Route B order `Y14` then passed JLC review with the coupon and both settings and is `待付款` at `￥0.00`. This is sufficient operational evidence for the project’s order standard; no vendor clarification is required. The public coupon guide's impedance wording remains a documentation difference, not an active project blocker. The coupon account entry was `2-4层沉金EDA专用券`, valid `2026-12-22` through `2027-01-22`.

The same preview confirms Route A is outside the published free-coupon single-board scope because Route A is a customer panel. No Route A order was attempted. Route B was submitted as JLC order `Y14` at `2026-12-23 17:27` after resolving the required checkout fields. JLC review has passed and the order is now **待付款** (awaiting payment); the order list shows `￥0.00` and `未支付`. No payment was made. Production-file interpretation, via-mask treatment, and other project audit findings remain open. Prototype DFM and other audit findings remain open. The native EPRO/EPRO2 archives uploaded through the ordinary file-upload page were accepted for upload but that page reported parsing failure. Do not assume this establishes the parser's root cause. Do not relax manufacturing settings to obtain a coupon.

For Route B order `Y14` on 2026-12-23, the owner requested no SMT, no paid production-proof confirmation, the free JLC customer code, the lowest-cost shipping choice, and no payment. The native single-board checkout was set to 4 layers, `9.93 × 3.83 cm`, 5 pcs, `1.6 mm`, `JLC04161H-3313`, `+/-20%`, outer `1 oz` / inner `0.5 oz`, green mask, `1 µin` ENIG, no bevel, no JLC SMT or stencil, and no shipment label. The 2–4-layer ENIG EDA coupon applied (`-CNY 50`); standard quality contract removed the optional CNY 10 compensation service. The owner declined paid 2-confirmation (CNY 3) and multiple-confirmation (CNY 10) production-proof choices; `不需要` was selected. The free JLC customer code was selected with location `无要求`. Final order confirmation was manual to prevent automatic deduction. The owner’s combined-shipping preference was applied with free JD economy shipping (the free SF option did not support combined-shipping binding). On the final order list, `Y14` is `待付款`, shows `￥0.00` / `未支付`, and has not been paid.

**Pure-free-order limitation:** A zero-cost PCB order does not include a free production-proof confirmation service. In the observed JLC China checkout, the production-proof confirmation choices were paid (2 confirmations CNY 3; multiple confirmations CNY 10), so the pure-free order selected `不需要`. This applies to pure-free checkout orders generally, not only to Y14. JLC review followed by the customer's separate `确认` is not production-proof review: it accepts the reviewed order and releases manufacture using the submitted design files. Do not imply that a free order can be inspected through a pre-production proof stage unless the checkout explicitly includes one.

**Observed no-charge options (JLC China checkout, 2026-12-23; recheck the order summary before submission):**

| Option | Observed choice | Cost/evidence boundary |
| --- | --- | --- |
| PCB coupon | `2-4层沉金EDA专用券` | Applied as `-CNY 50`; checkout displayed PCB free. JLC approved Route B order `Y14` with `JLC04161H-3313` and `+/-20%`. Public single-board scope still excludes the Route A customer panel. |
| Controlled impedance | `JLC04161H-3313`, `+/-20%` | Checkout offered the project’s free `+/-20%` tier. This is the vendor’s available tolerance option, not a guarantee that the board measures within a tighter range. Do not substitute another stackup. |
| Production proof on a pure-free order | `不需要` | No free production-proof confirmation was offered. Available choices were paid (`确认2次` CNY 3; `确认多次` CNY 10). A zero-cost order therefore has no pre-production proof-review stage. |
| Board mark | `加嘉立创客编（免费）`, location `无要求` | Free; adds a JLC customer identifier to the board. This owner-approved order choice supersedes the prior draft’s unresolved mark choice for this draft only. |
| SMT and stencil | `不需要` / `不需要` | Route B bare-board build; no SMT or stencil service requested. |
| Finish and board options | Green mask, `1 µin` ENIG, `1.6 mm`, no bevel | Green mask, thickness and no-bevel selections had no separately displayed charge; ENIG is explicitly a paid process but the coupon offset the PCB line in this order. |
| Included checkout services | AOI + flying probe; standard quality contract; electronic receipt; no stencil | These were selected with no separate fee in the preview. Do not infer that optional reports or special quality services are included. |
| Free delivery candidates | SF e-commerce, JD economy, EMS standard | All three displayed `包邮` / CNY 0. The selected SF e-commerce service rejected combined-shipping binding; JD economy was also CNY 0 and accepted the binding preference. Current draft uses JD economy, estimated 2–4 days. |
| Free delivery speed | `72–96 小时免费加急（出货率95%）` | Displayed as the selected free lead-time option. It is a vendor estimate, not a delivery guarantee. |
| Shipping binding | `不同交期订单一起发货(省运费)` | Preferred by the owner to reduce shipping cost. Binding can defer dispatch until eligible orders are ready; no other order is currently established as combinable. |
| Order confirmation | `手动确认订单` | Prevents system auto-deduction. After JLC review, the customer-facing `确认` accepts the order and releases production using submitted files; it is not a production-proof check. |

**Route B via-mask selection (JLC China checkout, 2026-12-23):** `过孔盖油` was rejected by the form with “current layer stack does not support via cover; choose another via-mask process.” The prior Route A checkout record also found this default cover option invalid and used `过孔塞油` to proceed. The current Route B form accepted the UI option `过孔塞油` without a visible surcharge; JLC approved order `Y14` with that choice and the order remains unpaid. Record the process as **via plugging (solder-mask ink)** (`过孔塞孔（塞油墨）`): unlike `过孔盖油`, which covers the via annular pads while leaving the barrel unfilled, this process pushes solder-mask ink into the via hole. It is not resin plugging or copper cap plating. JLC notes via plugging can reduce yellowing/open-hole issues, but warns filling may not be guaranteed for single-side-open vias. **For Gerber files, production follows the via attributes in the Gerber files**; the order-page via dropdown does not override them. References: [JLC via-process comparison](https://www.jlc.com/portal/server_guide_15544.html) and [JLC Gerber via-mask setting guidance](https://www.jlc.com/portal/server_guide_4055.html). Verify the actual submitted manufacturing representation and file attributes in the production proof.

**Important price distinctions:** the checkout identifies ENIG as a paid process (`沉金（收费）`), and the current EDA coupon offsets the displayed CNY 50 PCB price. Do not describe ENIG itself as free or assume the coupon will apply after submission. At this snapshot the coupon reduced the PCB line by CNY 50, shipping was marked `包邮`, and the checkout displayed PCB free / estimated payable free. The order summary is authoritative for this draft only.

The submitted order list shows `Y14` at `￥0.00`, shipping `包邮`, status `待付款`, and payment status `未支付`; order details show customer confirmation pending after JLC review. Public JLC references: [coupon terms](https://www.jlc.com/portal/server_guide_65083.html), [customer-code choices](https://www.jlc.com/portal/q1i13222.html), and [order service guidance](https://www.jlc.com/portal/server_guide_114.html). The order-list amount does not close the electrical or CAM gates, and this pure-free order has no production-proof review stage.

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
- **Next Resubmission Sequence**: Generate and independently validate the intended Route A panel → obtain the order page through the EasyEDA Pro entry above and wait for full parse → lock L1–L4 mapping + parameters below → paste remark → upload `bom/jlc_preview_native/PCIe_to_M2_native_jlc_cpl_preview.csv` for Item #3 visual preview → obtain manual CAM proof and owner sign-off before payment or production release.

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

None of the criteria below are verified until physical boards arrive. Keep `announce/04-power-budget.md` tightened until all four pass. **Release gate** is defined at the **`2.5 A` (`8.25 W`) continuous product target** (for 5 GHz-only Wi-Fi NICs such as MT7916 and low-power PCIe Gen3 client NVMe SSDs); **`3 A` continuous** is retained strictly as an optional **engineering stress test** for extra margin characterization, not a Rev A release blocker.

### 3.1 J2 / SSD `3.3 V` Voltage Window, Bidirectional Load-Step & Ripple
- **Condition**: `25 ± 5 °C` ambient, `+12 V` input, **`2.5 A` sustained release gate** (plus optional `3 A` engineering stress test), **bidirectional load-step transients** (`light load → 2.5 A` and `2.5 A → light load`), and cold startup across J2 `3.3 V` rail. Record load-step slew rate, step duration, and oscilloscope measurement bandwidth alongside waveforms for reproducibility.
- **Pass (final veto)**:
  - Steady-state terminal voltage: **`3.135–3.465 V`** (`3.3 V ± 5%` NVMe window; static `1%` worst-case bounds `3.20174 V` / `3.40076 V` leave `66.74 mV` lower and `64.24 mV` upper static headroom);
  - Load-up (`light → 2.5 A`) minimum droop: **`>= 3.135 V`**;
  - Load-dump (`2.5 A → light`) maximum overshoot: **`<= 3.465 V`**;
  - Startup overshoot: **`<= 3.465 V`**;
  - Steady-state AC-coupled ripple (`>= 10 MHz` BW): **`< 50 mV pk-pk`**.
  - Terminal/transient voltage staying within **`3.135–3.465 V`** holds **final veto** over standalone drop/ripple passes (at the worst-case `1%` static lower bound of `3.2017 V`, a `65 mV` drop leaves only `1.74 mV` margin).
- **Fail Action**: Upgrade `RFB1/RFB2` from `1%` to `0.1%` (tightens worst-case static bounds from `3.20174–3.40076 V` to `3.24558–3.35458 V`, recovering **`43.84 mV`** lower-bound margin — from `66.74 mV` to `110.58 mV` — and **`46.18 mV`** upper-bound margin — from `64.24 mV` to `110.42 mV`) or revise decoupling/layout.

### 3.2 `U1` / `L1` Thermal Steady-State
- **Condition**: Current-limited bring-up (`0.1 A` initial) → no-load `5 min` → **`2.5 A` sustained release gate** (plus optional `3 A` stress test) until thermal steady state (`25 ± 5 °C` ambient).
- **Pass**: `U1` case `<= 60 °C` and `L1` case `<= 60 °C` at `2.5 A` sustained.
- **Fail Action**: Add thermal vias, wider copper pour, or heatsink pad and re-verify.

### 3.3 J2 Per-Pin Current Sharing & Contact Temperature Rise
- **Context**: UMAX `91302-42-067RDM` rates `0.5 A/pin` (`4.5 A` across 9 pins), operating temp `-40..80 °C`, with unpublished contact resistance `r_c`. Dual-feed `In1.Cu` `1.524–1.600 mm` trunk + `F.Cu` tie + `4` stitching vias (2 per feed end) historically modeled peak `~0.456 A` at `3 A` (`~0.380 A` linearly scaled at `2.5 A`, `24%` below `0.5 A/pin`, `r_c = 30 mΩ` assumed; crossover `r_c = 18.32–18.36 mΩ`, uncertainty band `18.32–27.87 mΩ`). PCI-SIG M.2 Socket 3 spec budgets `2.5 A`, matching the Rev A continuous product target.
- **Condition**: Target M.2 card (MT7916 / low-power NVMe) or **`2.5 A` constant-current load** to thermal steady state (`25 ± 5 °C` ambient); optional `3 A` stress test if characterizing higher-power expansion.
- **Pass**:
  - Copper temp rise at both J2 feed points `<= 20 °C`;
  - J2 housing max surface temp `<= 70 °C` (`10 °C` margin below `80 °C` hard limit);
  - No isolated local hotspot (`> 10 °C` above adjacent housing);
  - Source-to-far-pin `3.3 V` drop `<= 65 mV` at `2.5 A` (`<= 80 mV` at `3 A` stress test), **subject to §3.1 terminal/transient `>= 3.135 V` final veto**;
  - For any future `3 A` promotion: verify `r_c >= 18.32 mΩ` (if `r_c < 18.32 mΩ`, keep continuous load locked at `<= 2.5 A`).
- **Fail Action**: Measure per-pin current with a 9-channel shunt fixture to locate overloaded pins and respin.

### 3.4 `CIN` / `COUT` Case Temp & Capacitance Drift
- **Context**: `L1 = 6.8 µH` (`CKST0605-6.8uH/M`, `Isat = 7.0 A`, `ILpeak = 3.52 A` nominal at `3 A` / `3.254 A` worst-case at `2.5 A`) yields `~1.04 A` inductor ripple (`0.149 A/cap` on `COUT1/COUT2`, `0.680 A/cap` on `CIN1/CIN2`). MLCC datasheets omit ripple-fatigue ratings, so bench verification is required.
- **Condition**: `25 ± 5 °C` ambient, `+12 V` input, **`2.5 A` release-gate load** (plus optional `3 A` stress test) for `30 min`; measure `1 kHz` LCR capacitance before (`T0`) and after.
- **Pass**: Each of `CIN1/CIN2/COUT1/COUT2` case temp `<= 65 °C`; capacitance drift `<= 15%` from `T0`.
- **Fail Action**: Derate via larger package, additional parallel caps, or spread layout.
