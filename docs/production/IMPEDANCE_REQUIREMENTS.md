# Controlled-Impedance Requirements (`PCIe_to_M2`)

Formal fabrication constraint for `PCIe_to_M2_readonly_baseline/pcb/PCIe_to_M2.epcb2`. **Do not bundle inside the JLCPCB CAM/DFM Gerber ZIP**; supply separately and lock matching parameters on the order page.

## 1. Stackup & Material Parameters

| Parameter | Locked Requirement |
| --- | --- |
| Layer Count | 4 layers (`F.Cu`, `In1.Cu`, `In2.Cu`, `B.Cu`) |
| Nominal Board Thickness | `1.6 mm` |
| Only Allowed Stackup | **`JLC04161H-3313`** (standard order stackup; verified in the owner's prior use and JLC-approved order `Y14`) |
| Actual Stackup Thickness | `~1.5642 mm +/-10%` (`0.0358 mm` below `1.6 mm` nominal) |
| Copper Weights | Outer `1 oz` / Inner `0.5 oz` |
| Prepreg Dielectric Constant (`εr`) | `3313`: **`4.1`** (JLCPCB official; core `4.6`, solder mask `3.8`). Loss tangent `0.018` in CAD is an unofficial placeholder (not published by JLCPCB). |

## 2. Differential Impedance Target

| Signal Layer | Reference Plane | Coupling | Target `Zdiff` | Trace Width | Pair Gap | Order Option |
| --- | --- | --- | --- | --- | --- | --- |
| `F.Cu` (`L1`) | `In1.Cu` (`L2`, GND) | Edge-coupled diff | `85 Ω` | `0.1575 mm` | `0.1524 mm` | Free `+/-20%` impedance control |
| `B.Cu` (`L4`) | `In2.Cu` (`L3`, GND) | Edge-coupled diff | `85 Ω` | `0.1575 mm` | `0.1524 mm` | Free `+/-20%` impedance control |

The order standard is `JLC04161H-3313` with the free `+/-20%` impedance-control option. The owner has previously used this exact pair, and JLC approved order `Y14` with the pair and the EDA coupon. No coupon/impedance vendor clarification is required for this order standard. The tolerance is the vendor's selected control tier; it is not independent measurement evidence for the fabricated impedance.

Applies to the long coupled segments between `J1` (PCIe edge) and `J2` (M.2 socket) for all 9 high-speed pairs: `REFCLK_P/N`, `PET0_P/N`–`PET3_P/N`, and `PER0_P/N`–`PER3_P/N`. Short connector fanout and taper segments may narrow locally.

## 3. Fabrication & Substitution Guardrails

1. **No silent stackup substitution**:
   - `JLC04161H-1080` is rejected by JLCPCB for free prototyping.
   - `JLC04161H-7628` requires `0.2896 mm` trace width (`1.84×` wider) for `85 Ω` — full re-route required; never substitute directly.
   - Paid `A`-series stackups (`3313A`/`7628A`/`1080A`, ~¥302 fee) and `"No requirement"` (zero impedance control) are forbidden.
   - Any stackup change requires re-calculating `85 Ω` geometry in the JLCPCB calculator, updating `PCIe_to_M2_readonly_baseline/pcb/PCIe_to_M2.epcb2` and high-speed differential routing, and re-running full DRC/reference-plane/online-DFM closure.
2. **Tolerance discipline**: Nominal target is `85 Ω`. Owner selected the free `+/-20%` impedance-control tier (`2026-09-15`). `68–102 Ω` is the arithmetic range for risk analysis only—do not claim it as a vendor-guaranteed finished-board window unless confirmed on the final order.
3. **CAM adjustments**: If factory CAM proposes changing trace width, gap, stackup, or copper weight, require updated engineering files and owner approval before fabrication.
4. **Items still subject to vendor confirmation**: Pressed dielectric thickness, finished copper weight, post-etch trace/gap vs. `85 Ω`, and measured `3313` Dk/loss or coupon report (if available).

## 4. Sources
- PCB source: `PCIe_to_M2_readonly_baseline/pcb/PCIe_to_M2.epcb2` (migrated from `archive/kicad-10-baseline`; formal routing audit `2026-08-18`).
- JLCPCB capabilities & dielectric constants (`2026-09-15` check): `https://jlcpcb.com/capabilities/pcb-stackup` and `https://jlcpcb.com/impedance`.
