# PCIe x4 to M.2 M-Key — Bill of Materials & Power Design

This document is the merged authority combining component selection, power design, and sourcing policy for the first prototype. It is not a final BOM. Stock, assembly class, substitution, footprints, and prices must be rechecked during BOM/CPL upload.

## 1. Component Summary Table

| Ref | Value / Function | Manufacturer | MPN | JLC / LCSC Part # | Footprint | Status |
| --- | --- | --- | --- | --- | --- | --- |
| `J1` | PCIe x8-mechanical / x4-active edge | — | — | — | PCB-local modified `Connector_PCBEdge:BUS_PCIexpress_x4` active pads with x8 mechanical outline/no-copper dummy span | Placed; JLC gold-finger acceptance conditional (board ≤110×38mm, chamfer rule) |
| `J2` | M.2 M-key socket, 67P, 0.5 mm pitch, right-angle SMT, 4.2 mm | UMAX | `91302-42-067RDM` | `C601195` | `Production:UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195` | Placed; DRC-clean; needs pin-1/front-side insertion & JLC BOM/CPL acceptance before lock |
| `U1` | 4.75–23 V in, 3 A sync buck, ESOP-8 exposed pad, ~350 kHz | Axelite | `AX3484ESA` | `C211632` | ESOP-8 exposed-pad (EasyEDA) | **Selected.** JLCPCB-native, SMT assembly, Economic/Standard PCBA. Pinout confirmed compatible. |
| `L1` | `10 uH` power inductor, 4 A / 5 A sat, 68 mΩ, molded, 7.4×6.6 mm | CENKER | `CKST0603-10uH/M` | `C3002639` | 7.4×6.6 mm (EasyEDA) | Preferred candidate; verify pad geometry, height, and thermal rating before lock |
| `CIN1`, `CIN2` | `10 uF / 50 V` input caps, 1206, X7R | CCTC | `TCC1206X7R106K500HT` | `C5449000` | 1206 | Preferred candidate; verify DC bias |
| `COUT1`, `COUT2` | `22 uF` output caps, 0805, 16 V, X5R | FH | `0805X226M160NT` | `C129302` | 0805 | Preferred candidate; verify DC bias & transient margin |
| `CBOOT1` | `0.1 uF` bootstrap cap, 0603, 50 V, X7R | YAGEO | `CC0603KRX7R9BB104` | `C14663` | 0603 | JLCPCB-native; if stock low use equivalent 0603/0805 X7R |
| `CSS1` | `0.1 uF` soft-start cap, 0603, 50 V, X7R | YAGEO | `CC0603KRX7R9BB104` | `C14663` | 0603 | JLCPCB-native |
| `CCOMP1` | `3.3 nF` compensation cap, 0603, 50 V, X7R | Samsung | `CL10B332KB8NNNC` | `C1613` | 0603 | JLCPCB-native |
| `CP` | DNP / open | — | — | — | 0603 placeholder | Optional COMP-to-GND; not placed unless stability review needs it |
| `RFB1` | `61.9 kOhm` feedback top, 0603, 1% | TBD | TBD | TBD (JLC Basic/Extended) | 0603 | First-pass AX3484 value; exact part open for BOM upload |
| `RFB2` | `24 kOhm` feedback bottom, 0603, 1% | TBD | TBD | TBD (JLC Basic/Extended) | 0603 | Value set; exact part open |
| `RCOMP1` | `13 kOhm` compensation resistor, 0603, 1% | TBD | TBD | TBD (JLC Basic/Extended) | 0603 | Must stay physically close to `COMP` |
| `REN1` | `100 kOhm` enable pull-up, 0603, 1% | TBD | TBD | TBD (JLC Basic/Extended) | 0603 | VIN to EN for automatic startup |
| `RACT1` | Activity LED resistor, `2.2 kOhm` first-pass | TBD | TBD | TBD (JLC Basic/Extended) | 0603 | Adjust after LED color/current choice |
| `DACT1` | Activity LED, green, 0603/0805 | TBD | TBD | TBD (JLC Basic/Extended) | 0603/0805 | Choose visible but low-current LED |
| `C_M2_1..4` | M.2 local decoupling | TBD | TBD | TBD (JLC Basic/Extended) | TBD | Four placeholders; final values depend on rail layout and module current |

### Schematic Plan — Symbol-to-Footprint Mapping

| Ref | KiCad Symbol | Footprint Library Reference |
| --- | --- | --- |
| `J1` | PCIe x8-mechanical / x4-active edge | Schematic uses x4 active pads; PCB uses a local modified edge footprint with x8 mechanical outline and copper-free dummy span |
| `J2` | M.2 M-key | `Production:UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195` |
| `U1` | AX3484ESA | ESOP-8 exposed-pad (EasyEDA / local data: `datasheets/easyeda/C211632.bettereasy.json`) |
| `L1` | 10 uH | 7.4×6.6 mm molded inductor (EasyEDA / C3002639) |
| `CIN1`, `CIN2` | 10 uF / 50 V | 1206 ceramic |
| `COUT1`, `COUT2` | 22 uF | 0805 ceramic |
| `CBOOT1`, `CSS1`, `CCOMP1`, `CP` | 0.1 uF / 3.3 nF / DNP | 0603 ceramic |
| `RFB1`, `RFB2`, `RCOMP1`, `REN1`, `RACT1` | Resistors | 0603 |
| `DACT1` | LED | 0603 or 0805 |
| `C_M2_1..4` | Decoupling | TBD |

## 2. Buck Regulator — AX3484ESA / C211632

### 2.1 Selection

- **Manufacturer:** Axelite
- **Part number:** `AX3484ESA`
- **JLCPCB number:** `C211632`
- **Package:** ESOP-8 exposed pad
- **Key specs:** 4.75 V to 23 V input, 3 A synchronous step-down, ~350 kHz typ. switching frequency
- **Sourcing:** JLCPCB-native — EasyEDA symbol/footprint exists, SMT assembly supported, Economic/Standard PCBA listed. Local EasyEDA data downloaded at `datasheets/easyeda/C211632.bettereasy.json`.
- **Datasheet mirror:** https://www.micro-bridge.com/data/Axelite/AX3484.pdf
- **JLCPCB page:** https://jlcpcb.com/partdetail/AxeliteTech-AX3484ESA/C211632

### 2.2 Why This Part

- JLCPCB-native with full SMT assembly support — no sourcing exception required.
- 3 A / ~350 kHz synchronous buck with ESOP-8 exposed-pad package.
- 3 A lowers the power-stage size, heat, inductor current requirement, and output capacitor burden.
- Pinout confirmed compatible with the existing U1 review footprint.
- This better matches the compact reference adapter layout, while avoiding the large visible bulk capacitor that is intentionally excluded from this project.

### 2.3 Pinout

| Pin | Name | Net / Function |
| --- | --- | --- |
| 1 | `BS` | Bootstrap capacitor to `SW` |
| 2 | `IN` | `+12V` input |
| 3 | `SW` | Switching node to inductor |
| 4 | `GND` | Ground |
| 5 | `FB` | Feedback divider |
| 6 | `COMP` | Compensation network |
| 7 | `EN` | Enable pull-up / control |
| 8 | `SS` | Soft-start capacitor |
| EP | `GND` | Exposed pad to ground copper and thermal vias |

### 2.4 Scope Limit

The 3 A target is a lean first-prototype target. The intended M.2 MT7916 direction is about 9 W maximum, 3 A recommended, 2.5 A minimum. At 9 W / 3.3 V, expected current is about 2.73 A, so AX3484ESA at 3 A is a compact, reasonable first-prototype choice with limited margin.

Full-load Wi-Fi transmit testing, startup testing, and regulator thermal checks are required before production confidence. If later testing shows brownouts, hot operation, or instability under SSD write bursts or MT7916 transmit load, revisit the AX3484ESA values, layout, thermal copper, module selection, or operating assumptions.

## 3. Power Stage Design

### 3.1 First-Pass Values

Design target: `VIN = 12 V` (PCIe slot), `VOUT = 3.3 V`, `IOUT = 3 A`, `fSW ~ 350 kHz`, `L = 10 uH`.

| Ref | First-Pass Value | Notes |
| --- | --- | --- |
| `L1` | `10 uH` | Shielded; saturation current should be comfortably above peak current. Prefer ≥4.5 A saturation for margin. Prefer lower DCR. |
| `CIN1`, `CIN2` | `10 uF / 50 V` each | Ceramic, close to IN/GND |
| `COUT1`, `COUT2` | `22 uF` each | Ceramic; voltage/package/DC-bias must be verified |
| `RFB1` | `61.9 kOhm` | Top feedback resistor. With AX3484's published `0.925 V` feedback/output-voltage floor and `RFB2 = 24 kOhm`, this gives about `3.31 V`; verify against the final AX3484 datasheet copy before production lock. |
| `RFB2` | `24 kOhm` | Bottom feedback resistor; verify V_REF from AX3484 datasheet |
| `RCOMP1` | `13 kOhm` | Compensation resistor; verify from AX3484 datasheet |
| `CCOMP1` | `3.3 nF` | Compensation capacitor; verify from AX3484 datasheet |
| `CP` | DNP / open | Optional COMP-to-GND capacitor |
| `CBOOT1` | `0.1 uF` | BS to SW bootstrap capacitor |
| `CSS1` | `0.1 uF` | Soft-start capacitor; verify from AX3484 datasheet |
| `REN1` | `100 kOhm` | IN to EN for automatic startup; verify EN threshold from AX3484 datasheet |

### 3.2 Ripple & Peak Current Calculations

```
Duty estimate = VOUT / VIN = 3.3 / 12 = 0.275

Inductor ripple current:
Delta_IL = (VIN - VOUT) * Duty / (L * fSW)
         = (12 - 3.3) * 0.275 / (10 uH * 350 kHz)
         = about 0.68 A peak-to-peak

Inductor peak current:
I_peak = IOUT + Delta_IL / 2
       = 3.0 + 0.68 / 2
       = about 3.34 A
```

**Practical consequence:** Pick an inductor with saturation current clearly above 3.34 A. Prefer ≥4.5 A saturation current for first prototype margin. Prefer lower DCR because this board has little thermal headroom. Confirm the AX3484 upper-switch current limit from the datasheet.

### 3.3 Thermal Analysis

```
POUT = 3.3 V × 3 A = 9.9 W

If efficiency = 90%:  loss ≈ 9.9 × (1/0.90 − 1) = 1.1 W
If efficiency = 85%:  loss ≈ 9.9 × (1/0.85 − 1) = 1.75 W
```

ESOP-8 exposed-pad thermal performance depends heavily on layout copper. The AX3484 datasheet thermal resistance must be checked against the target PCB stackup. The design direction is compact but thermally sensitive. The first prototype should include:

- Exposed-pad GND solder area under `U1`.
- Multiple thermal vias from exposed pad to the GND plane.
- Short, wide IN/GND and SW/L1/COUT loops.
- Enough +3.3 V copper area to avoid hot narrow traces.
- Full-load thermal test with the intended M.2 module.

### 3.4 What Remains Open

- Exact AX3484ESA footprint must be verified against the Axelite package drawing and JLC/EasyEDA data.
- Feedback divider was corrected away from the previous baseline: `61.9 kOhm / 24 kOhm` targets about `3.31 V` using AX3484's published `0.925 V` feedback/output-voltage floor. Recheck exact values against the final AX3484 datasheet copy before production lock.
- Compensation values must be recalculated from the AX3484 datasheet.
- EN threshold must be checked from AX3484 datasheet; `100 kOhm` pull-up to `IN` may need adjustment.
- Soft-start capacitance must be verified against AX3484 SS pin behavior.
- Inductor package, DCR, saturation current, and height are not locked.
- Capacitor package, voltage rating, dielectric, and DC-bias derating are not locked.
- Thermal performance must be measured on the first prototype.
- MLCC effective capacitance can be much lower under DC bias. Output transient behavior should be tested on the first prototype.

## 4. PCIe Edge & M.2 Socket

### 4.1 J1 — PCIe Edge Fingers

- **PCB footprint:** local modified PCIe edge footprint based on KiCad `Connector_PCBEdge:BUS_PCIexpress_x4` active pads, with x8-length mechanical edge and copper-free dummy span.
- **Pad convention:** A pads on `B.Cu`, B pads on `F.Cu` (KiCad standard). A/B orientation passes by KiCad convention.
- **Board outline:** Follows `SPEC-PCIE-to-M.2.dxf` mechanical intent, with allowance for J1-region horizontal micro-adjustment.
- **x8 dummy span:** The design keeps only x4 electrical copper while preserving x8 mechanical length. Remaining x4-length span is dummy mechanical and copper-free. The middle relief cutout between active x4 and dummy span is retained for x4-slot physical compatibility. The x8 dummy span must not gain exposed copper.
- **JLCPCB manufacturing:** Conditional — the board is about 110 mm × 38 mm, and JLCPCB's gold-finger rules state chamfers are not available on boards smaller than 5 cm × 5 cm.

### 4.2 J2 — M.2 M-Key Socket

- **Manufacturer:** UMAX
- **Part number:** `91302-42-067RDM`
- **JLCPCB number:** `C601195`
- **Description:** M.2 NGFF, M-key, 67P, 0.5 mm pitch, right-angle SMT, 4.2 mm height, female.
- **Sourcing:** JLCPCB-native — EasyEDA library, SMT assembly, Economic/Standard PCBA. Local EasyEDA data and UMAX/JLC drawing downloaded (`datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf`).
- **Status:** Placed as PCB J2; DRC-clean after pad-orientation and silkscreen cleanup. Downloaded drawing confirms 4.2 mm / 67-contact / M-key identity. Missing-pad pattern matches current M-key footprint.
- **Before BOM lock:** Verify pin-1/front-side insertion, JLC BOM/CPL acceptance, shield tabs, locating posts, and 2280 card insertion geometry.
- **Reference only:** TE `1-2199230-5` / `C590854` is kept as a geometry reference only; production sourcing favors JLC-native `C601195`.

## 5. Passive Components

### 5.1 Power Inductor — L1

- **Candidate:** CENKER `CKST0603-10uH/M`, JLCPCB `C3002639`.
- **Specs:** 10 uH, 4 A rated / 5 A saturation, 68 mΩ DCR, molded, 7.4 × 6.6 mm.
- **Why:** Better fit than larger 10 mm-class inductors while staying above the calculated 3.34 A peak. JLCPCB-native: part page, EasyEDA library, SMT assembly, Economic/Standard PCBA.
- **Before lock:** Verify exact land pattern against supplier drawing or JLC/EasyEDA package data; confirm height, pad geometry, saturation current, and thermal behavior.
- **JLCPCB page:** https://jlcpcb.com/partdetail/Cenker-CKST0603_10uHM/C3002639

### 5.2 Input Capacitors — CIN1, CIN2

- **Candidate:** CCTC `TCC1206X7R106K500HT`, LCSC `C5449000`.
- **Specs:** 1206, 10 uF, 50 V, X7R.
- **Why:** Higher voltage rating is appropriate for the 12 V input rail and DC-bias margin. LCSC page shows EasyEDA model, in stock.
- **Before lock:** Verify exact land pattern against supplier drawing; verify DC-bias behavior and assembly availability.
- **LCSC page:** https://www.lcsc.com/product-detail/C5449000.html

### 5.3 Output Capacitors — COUT1, COUT2

- **Candidate:** FH `0805X226M160NT`, LCSC `C129302`.
- **Specs:** 0805, 22 uF, 16 V, X5R.
- **Why:** LCSC page shows EasyEDA model, in stock.
- **Before lock:** Verify DC-bias derating. Confirm whether 0805 is enough for transient margin or whether 1206/1210 is needed. Add more capacitance if transient/stability testing requires it.
- **LCSC page:** https://www.lcsc.com/product-detail/C129302.html

### 5.4 Bootstrap & Soft-Start Capacitors — CBOOT1, CSS1

- **Candidate:** YAGEO `CC0603KRX7R9BB104`, JLCPCB/LCSC `C14663`.
- **Specs:** 0603, 100 nF, 50 V, X7R.
- **Status:** JLCPCB-native — Basic, EasyEDA library, SMT assembly, Economic/Standard PCBA. If stock is low during BOM upload, use an equivalent 0603/0805 100 nF X7R part.

### 5.5 Compensation Capacitor — CCOMP1

- **Candidate:** Samsung `CL10B332KB8NNNC`, JLCPCB `C1613`.
- **Specs:** 0603, 3.3 nF, 50 V, X7R.
- **Status:** JLCPCB-native. Use the same package family as the review footprint unless compensation recheck changes it.

### 5.6 Resistors — RFB1, RFB2, RCOMP1, REN1, RACT1

- All resistors are 0603 1% (or better). Feedback accuracy affects output voltage.
- Exact JLC Basic or Extended part numbers will be selected during BOM upload since they do not drive layout as strongly as the buck IC, inductor, and power capacitors.
- `RCOMP1` must be placed physically close to `COMP`.
- `RACT1` (2.2 kΩ first-pass) adjusts after LED color/current selection.

### 5.7 Activity LED — DACT1

- Green 0603 or 0805 LED, referenced to +3.3 V through `RACT1`.
- Choose a visible but low-current LED. Exact part from JLC Basic or Extended during BOM upload.
- The +3.3 V power LED is omitted in the lean review layout unless it becomes useful later.

### 5.8 M.2 Local Decoupling — C_M2_1..4

- Four small decoupling placeholders in a compact group near M.2 socket.
- Do not overfill the connector escape area.
- Final values depend on rail layout and module current.
- Exact parts TBD from JLC Basic/Extended during BOM upload.

## 6. Sourcing Policy

### 6.1 Tiers

| Tier | Meaning | Use In This Project |
| --- | --- | --- |
| Tier 1 | JLCPCB part page exists, EasyEDA symbol/footprint exists, SMT assembly supported, PCBA type listed | Preferred for production-candidate parts. |
| Tier 2 | LCSC part page exists, EasyEDA model exists, stock or RFQ path exists | Acceptable, especially for connectors and passives, but recheck stock during BOM upload. |
| Tier 3 | JLC global sourcing, consignment, Taobao, DigiKey, or hand assembly | Exception path only; must have a reason and explicit risk note. |

### 6.2 Audit Summary

| Function | Current Direction | JLC/LCSC Status | Decision |
| --- | --- | --- | --- |
| M.2 socket `J2` | UMAX `91302-42-067RDM`, `C601195` | JLCPCB page: Tier 1 (EasyEDA library, SMT assembly, Economic/Standard PCBA). Local EasyEDA data and drawing downloaded. | Placed as PCB `J2`; DRC-clean. Verify pin-1/front-side insertion and JLC BOM/CPL acceptance before BOM lock. |
| Buck `U1` | Axelite `AX3484ESA`, `C211632` | JLCPCB page: Tier 1 (EasyEDA library, SMT assembly, Economic/Standard PCBA). Local EasyEDA data downloaded. | **Selected.** Pinout confirmed compatible. Verify values from AX3484 datasheet before production lock. |
| Buck inductor `L1` | CENKER `CKST0603-10uH/M`, `C3002639` | JLCPCB page: Tier 1 (EasyEDA library, SMT assembly, Economic/Standard PCBA). | Preferred JLC-native candidate. |
| Input caps `CIN1/CIN2` | CCTC `TCC1206X7R106K500HT`, `C5449000` | LCSC page: Tier 2 (EasyEDA model, in stock). | Preferred candidate, still verify DC bias. |
| Output caps `COUT1/COUT2` | FH `0805X226M160NT`, `C129302` | LCSC page: Tier 2 (EasyEDA model, in stock). | Preferred candidate, still verify DC bias and transient behavior. |
| Small caps `CBOOT1`, `CSS1`, `CCOMP1` | `C14663`, `C1613` | JLCPCB pages: Tier 1 (Basic, EasyEDA libraries, SMT assembly). | Good JLC-native/default choices. |
| Small resistors and LED | TBD | TBD | Open. Pick from JLC Basic or Extended parts during BOM upload; use JLC parts first. |

### 6.3 Rules

- Prefer JLCPCB / LCSC parts that have usable JLCPCB/LCSC pages, EasyEDA libraries, datasheets, and SMT assembly support.
- Use Taobao, independent distributors, consignment, DigiKey, or hand assembly only when a critical part cannot be sourced or assembled through JLCPCB/LCSC with acceptable risk.
- Exact resistor/LED small-part C-numbers can be selected later during BOM upload because they do not drive layout as strongly as the buck IC, inductor, and power capacitors.
- AX3484ESA / C211632 stock and assembly class must be rechecked during BOM/CPL upload.

## 7. Layout Consequences

### 7.1 Buck Power-Loop Priorities

1. Place `CIN1/CIN2` tight between `IN` and `GND`.
2. Keep `U1` exposed pad strongly tied to GND.
3. Keep `SW` copper compact: `U1 SW -> L1` only.
4. Place `CBOOT1` directly between `BS` and `SW`.
5. Place `COUT1/COUT2` after `L1`, close to the output return.
6. Route feedback from the quiet +3.3 V output node, not from noisy SW copper.
7. Keep `FB`, `COMP`, and `SS` away from `SW`.
8. Keep feedback and compensation parts close to `U1`.
9. Keep the entire buck island away from REFCLK and PCIe differential pairs.
10. Add exposed-pad thermal vias under `U1`.

### 7.2 Current PCB Status

The current PCB includes first-pass candidate footprint sizing for the most layout-sensitive buck parts:

1. `L1` is shown with a 7.4 mm × 6.6 mm-class candidate footprint for `C3002639`.
2. `CIN1/CIN2` are shown as 1206-size input capacitor footprints for `C5449000`.
3. `COUT1/COUT2` are shown as 0805-size output capacitor footprints for `C129302`.
4. The buck island remains DRC-clean after these larger candidate footprints were placed.

### 7.3 Next PCB Pass Actions

1. Verify the exact `C3002639`, `C5449000`, and `C129302` land patterns against the supplier drawings or JLC/EasyEDA package data.
2. Confirm whether `COUT1/COUT2` should stay 0805 or become 1206/1210 for better DC-bias margin.
3. Verify JLCPCB BOM/CPL preview acceptance for `C601195` and AX3484ESA footprint.
4. Keep feedback and compensation parts close to `U1` and away from `SW`.
5. Keep `SW -> L1` short and compact.
6. Add exposed-pad thermal vias for `U1`.
7. Use 0603 or larger passives where practical to keep hand-rework possible.
8. Use local decoupling near the M.2 socket, but do not overfill the connector escape area with capacitors.
9. The candidate footprints are sizing aids, not supplier-verified production footprints — verify before production lock.

### 7.4 Risk Notes

- AX3484ESA / C211632 is the selected buck IC and is JLCPCB-native. Stock and assembly class must be rechecked during BOM/CPL upload.
- The compact `C3002639` inductor is a better layout fit, but exact height, pad geometry, and thermal current rating must be checked before footprint lock.
- MLCC effective capacitance can be much lower under DC bias. Output transient behavior should be tested on the first prototype.
- J1 edge-finger manufacturing remains conditional due to JLCPCB gold-finger chamfer limits on boards smaller than 5 cm × 5 cm.
- Whether final M.2 placement stays front-side or moves back-side to improve routing is not yet locked.
