# First-Pass BOM Candidates

This document records first-pass component candidates for schematic and layout work.

It is not a final BOM. Stock, assembly class, substitution, footprints, and prices must be rechecked during BOM/CPL upload.

## 1. Current Direction

Use `PCIe_to_M2_AX3484ESA_FIRST_PASS.md` as the electrical value authority, then select parts that are realistic for JLCPCB/JLC assembly.

Important status:

- AX3484ESA / C211632 is the selected buck regulator; first-pass values from the previous baseline must be verified against the AX3484 datasheet.
- Exact JLCPCB/LCSC part choices are still candidates.
- JLCPCB/LCSC sourcing is now preferred over Taobao, DigiKey, consignment, or hand assembly whenever the part is technically acceptable.
- `U1` AX3484ESA / C211632 is JLCPCB-native (EasyEDA library, SMT assembly, Economic/Standard PCBA).
- The inductor is now the most layout-sensitive power part.
- Sourcing priority and exceptions are tracked in `PCIe_to_M2_JLC_SOURCING_AUDIT.md`.

## 2. Candidate Table

| Ref | Value / Function | Candidate | Source / Part # | Status | Notes |
| --- | --- | --- | --- | --- | --- |
| `J2` | M.2 M-key socket | UMAX `91302-42-067RDM` | JLCPCB `C601195` | Placed as PCB J2; DRC-clean | 4.2 mm, 67P, female M.2-M key, EasyEDA library, SMT assembly, Economic/Standard PCBA, local EasyEDA data, and downloaded drawing support. Still needs JLC BOM/CPL acceptance and pin-1/front-side insertion confirmation before BOM lock. |
| `U1` | 12 V to 3.3 V / 3 A buck | Axelite `AX3484ESA` | JLCPCB `C211632` | **Selected.** JLCPCB-native, EasyEDA library, SMT assembly, Economic/Standard PCBA. Local EasyEDA data downloaded. | ESOP-8 exposed-pad, 3 A, 4.75-23 V, ~350 kHz. Pinout confirmed compatible. Values must be verified against AX3484 datasheet before production lock. |
| `L1` | `10 uH` power inductor | CENKER `CKST0603-10uH/M` | JLCPCB `C3002639` | Preferred layout candidate | `10 uH`, `4 A / 5 A`, `68 mOhm`, molded, `7.4 x 6.6 mm`. Better fit than larger 10 mm-class inductors while staying above the calculated `3.34 A` peak. |
| `CIN1`, `CIN2` | `10 uF / 50 V` input caps | CCTC `TCC1206X7R106K500HT` | LCSC `C5449000` | Preferred first-pass | `1206`, `10 uF`, `50 V`, X7R, in stock in the checked LCSC page. Higher voltage is appropriate for the 12 V input rail and DC-bias margin. |
| `COUT1`, `COUT2` | `22 uF` output caps | FH `0805X226M160NT` | LCSC `C129302` | Preferred first-pass | `0805`, `22 uF`, `16 V`, X5R, in stock in the checked LCSC page. Must account for DC-bias derating; add more capacitance if transient/stability testing requires it. |
| `CBOOT`, `CSS` | `0.1 uF` small caps | YAGEO `CC0603KRX7R9BB104` | JLCPCB/LCSC `C14663` | Candidate | `0603`, `100 nF`, `50 V`, X7R. If stock is low during BOM upload, use an equivalent 0603/0805 100 nF X7R part. |
| `CCOMP` | `3.3 nF` compensation cap | Samsung `CL10B332KB8NNNC` | JLCPCB `C1613` | Candidate | `0603`, `3.3 nF`, `50 V`, X7R. Use the same package family as current review footprint unless compensation recheck changes it. |
| `RFB1` | `75 kOhm` feedback top | 0603 1% resistor | JLC basic/extended resistor TBD | Value set; exact part open | Use 1% or better. Feedback accuracy affects output voltage. |
| `RFB2` | `24 kOhm` feedback bottom | 0603 1% resistor | JLC basic/extended resistor TBD | Value set; exact part open | Use 1% or better. |
| `RCOMP` | `13 kOhm` compensation resistor | 0603 1% resistor | JLC basic/extended resistor TBD | Value set; exact part open | Must stay close to `COMP`. |
| `REN` | `100 kOhm` enable pull-up | 0603 1% resistor | JLC basic/extended resistor TBD | Value set; exact part open | VIN to EN for automatic startup. |
| `R_ACT` | Activity LED resistor | `2.2 kOhm` first-pass | JLC basic/extended resistor TBD | Candidate | Adjust after LED color/current choice. |
| `D_ACT` | Activity LED | Green 0603/0805 LED | JLC basic/extended LED TBD | Open | Choose visible but low-current LED. |
| `C_M2_1..4` | M.2 local decoupling | Mix of `0.1 uF` and larger ceramics TBD | JLC basic/extended caps TBD | Open | Four placeholders are enough for review. Final values depend on rail layout and module current. |

## 3. Immediate Layout Consequences

The current PCB now includes first-pass candidate footprint sizing for the most layout-sensitive buck parts:

1. `L1` is shown with a 7.4 mm x 6.6 mm-class candidate footprint for `C3002639`.
2. `CIN1/CIN2` are shown as 1206-size input capacitor footprints for `C5449000`.
3. `COUT1/COUT2` are shown as 0805-size output capacitor footprints for `C129302`.
4. The buck island remains DRC-clean after these larger candidate footprints were placed.

The next PCB pass should:

1. Verify the exact `C3002639`, `C5449000`, and `C129302` land patterns against the supplier drawings or JLC/EasyEDA package data.
2. Confirm whether `COUT1/COUT2` should stay 0805 or become 1206/1210 for better DC-bias margin.
3. Keep feedback and compensation parts close to `U1` and away from `SW`.
4. Keep `SW -> L1` short and compact.
5. Add exposed-pad thermal vias for `U1`.

## 4. Risk Notes

- AX3484ESA / C211632 is the selected buck IC and is JLCPCB-native. Stock and assembly class must be rechecked during BOM/CPL upload.
- The current TE `C590854` M.2 connector footprint is useful, but production sourcing currently favors substituting JLC-native `C601195`; `C19188865` is paused due to key-gap mismatch.
- Local JLC/EasyEDA library data is now tracked in `PCIe_to_M2_JLC_LIBRARY_DATA_AUDIT.md`; do not treat live stock as locked until BOM/CPL upload.
- The compact `C3002639` inductor is a better layout fit, but exact height, pad geometry, and thermal current rating must be checked before footprint lock.
- The current candidate footprints are sizing aids, not supplier-verified production footprints.
- MLCC effective capacitance can be much lower under DC bias. Output transient behavior should be tested on the first prototype.
- Exact resistor/LED small-part C-numbers can be selected later during BOM upload because they do not drive layout as strongly as the buck IC, inductor, and power capacitors.

## 5. References

- AX3484ESA first-pass power design: `PCIe_to_M2_AX3484ESA_FIRST_PASS.md`
- JLCPCB `C211632` / Axelite `AX3484ESA`: https://jlcpcb.com/partdetail/AxeliteTech-AX3484ESA/C211632
- AX3484 public datasheet mirror: https://www.micro-bridge.com/data/Axelite/AX3484.pdf
- JLCPCB `C3002639` inductor: https://jlcpcb.com/partdetail/Cenker-CKST0603_10uHM/C3002639
- JLCPCB `C2041441` inductor alternate: https://jlcpcb.com/partdetail/BOURNS-SRP7050TA100M/C2041441
- JLCPCB power-inductor library entry for `C9185`: https://jlcpcb.com/parts/2nd/Inductors_Coils_Chokes/Power_Inductors_3050
- LCSC `C5449000` input capacitor: https://www.lcsc.com/product-detail/C5449000.html
- LCSC `C129302` output capacitor: https://www.lcsc.com/product-detail/C129302.html
- JLCPCB/LCSC `C14663` 100 nF capacitor: https://jlcpcb.com/partdetail/Yageo-CC0603KRX7R9BB104/C14663
- JLCPCB `C1613` 3.3 nF capacitor: https://jlcpcb.com/partdetail/1965-CL10B332KB8NNNC/C1613
- JLC-first sourcing audit: `PCIe_to_M2_JLC_SOURCING_AUDIT.md`
- JLC/EasyEDA library data audit: `PCIe_to_M2_JLC_LIBRARY_DATA_AUDIT.md`
- JLC M.2 socket alternate screen: `PCIe_to_M2_JLC_M2_SOCKET_ALTERNATE_SCREEN.md`
- JLCPCB `C601195` M.2 socket alternate: https://jlcpcb.com/partdetail/UMAX-91302_42067RDM/C601195
- Local UMAX/JLC `C601195` drawing: `datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf`
- JLCPCB `C19188865` M.2 socket alternate: https://jlcpcb.com/partdetail/SOFNG-PCIE67P42H/C19188865
- JLCPCB `C3040883` buck alternate: https://jlcpcb.com/partdetail/Monolithic_PowerSystems-MP2307DNZ/C3040883
- JLCPCB `C211632` buck alternate: https://jlcpcb.com/partdetail/AxeliteTech-AX3484ESA/C211632
- JLCPCB `C248609` buck alternate: https://jlcpcb.com/partdetail/245222-FR8209SPCTR/C248609
- JLCPCB `C207641` buck alternate: https://jlcpcb.com/partdetail/SilergyCorp-SY8253AIC/C207641
- JLCPCB `C6306034` buck alternate: https://jlcpcb.com/partdetail/7253335-MP2307DN_LFP/C6306034
