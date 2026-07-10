# First-Pass BOM Candidates

This document records first-pass component candidates for schematic and layout work.

It is not a final BOM. Stock, assembly class, substitution, footprints, and prices must be rechecked during BOM/CPL upload.

## 1. Current Direction

Use `PCIe_to_M2_RT8296A_FIRST_PASS.md` as the electrical value authority, then select parts that are realistic for JLCPCB/JLC assembly.

Important status:

- The RT8296A electrical values are now usable for schematic work.
- Exact JLCPCB/LCSC part choices are still candidates.
- JLCPCB/LCSC sourcing is now preferred over Taobao, DigiKey, consignment, or hand assembly whenever the part is technically acceptable.
- `U1` may require JLCPCB Global Sourcing, consignment, hand assembly, or a JLC-native alternate regulator if JLC cannot assemble `RT8296AHZSP`.
- The inductor is now the most layout-sensitive power part.
- Sourcing priority and exceptions are tracked in `PCIe_to_M2_JLC_SOURCING_AUDIT.md`.

## 2. Candidate Table

| Ref | Value / Function | Candidate | Source / Part # | Status | Notes |
| --- | --- | --- | --- | --- | --- |
| `J2` | M.2 M-key socket | TE `1-2199230-5` | LCSC `C590854` | Geometry reference; stock risk | Current footprint is based on LCSC/EasyEDA data, but local metadata shows stock risk. Evaluate JLC-native `C601195` before BOM lock. |
| `J2_ALT1` | M.2 M-key socket | UMAX `91302-42-067RDM` | JLCPCB `C601195` | Preferred JLC-native substitution candidate | 4.2 mm, 67P, female M.2-M key, EasyEDA library, SMT assembly, Economic/Standard PCBA, local EasyEDA data, and downloaded drawing support. Missing-pad pattern matches current M-key footprint; the `91302-32` footprint-title mismatch is a JLC preview warning, not currently a hard blocker. |
| `J2_ALT2` | M.2 M-key socket | SOFNG `PCIE-67P42H` | JLCPCB `C19188865` | Paused JLC-native lead | Local EasyEDA data downloaded, but missing-pad pattern does not match current M-key footprint. Do not use until key orientation and footprint are reconciled. |
| `U1` | 12 V to 3.3 V / 3 A buck | Richtek `RT8296AHZSP` | No public JLCPCB part found in this pass | Electrical baseline; sourcing exception | User-tested and electrically preferred. Keep as baseline, but do not treat as JLC-optimized until JLC global sourcing/consignment/hand assembly is accepted or a JLC-native alternate is selected. |
| `U1_ALT1` | 12 V to 3.3 V / 3 A buck | Axelite `AX3484ESA` | JLCPCB `C211632` | First practical JLC-native footprint-data candidate | 3 A, 4.75-23 V, about 350 kHz, exposed-pad ESOP/SOP-8 class, and local EasyEDA data downloaded. Needs pinout, compensation, and thermal comparison. |
| `U1_ALT2` | 12 V to 3.3 V / 3 A buck | Fitipower `FR8209SPCTR` | JLCPCB `C248609` | JLC-native footprint-data candidate | ESOP-8, 3 A, 4.5-23 V, 650 kHz, and local EasyEDA data downloaded. Needs a new regulator-specific value check. |
| `U1_ALT3` | 12 V to 3.3 V / 3 A buck | MPS `MP2307DN-LF-P` | JLCPCB `C6306034` | MP2307-family JLC data candidate | Related MP2307 family 3 A / 23 V-class part with local EasyEDA data downloaded. Use if the MP2307 path remains attractive. |
| `U1_ALT4` | 12 V to 3.3 V / 3 A buck | MPS `MP2307DN-Z` | JLCPCB `C3040883` | Page-level sourcing lead | JLCPCB page exists, but the EasyEDA download tool did not find this C-number in this pass. Do not footprint-lock from this entry alone. |
| `U1_ALT5` | 12 V to 3.3 V / 3 A buck | Silergy `SY8253AIC` | JLCPCB `C207641` | Low-priority JLC-native footprint-data candidate | TSOT-23-8, 3 A, 4.5-23 V, local EasyEDA data downloaded. Smaller package is less comfortable thermally. |
| `L1` | `10 uH` power inductor | CENKER `CKST0603-10uH/M` | JLCPCB `C3002639` | Preferred layout candidate | `10 uH`, `4 A / 5 A`, `68 mOhm`, molded, `7.4 x 6.6 mm`. Better fit than larger 10 mm-class inductors while staying above the calculated `3.35 A` peak. |
| `L1_ALT1` | `10 uH` power inductor | Bourns `SRP7050TA-100M` | JLCPCB `C2041441` | Higher-quality alternate | `10 uH`, `4 A`, `60 mOhm`, `7.5 A`, AEC-Q200, `7.3 x 6.6 mm`. Prefer if availability/cost is acceptable. |
| `L1_ALT2` | `10 uH` power inductor | SXN `SMDRH105R-100MT` | JLCPCB `C9185` | Larger fallback | `10 uH`, `25 mOhm`, `3.45 A / 5.1 A`, shielded, `10.4 x 10.3 mm`. Electrically attractive, but probably too physically large for the compact layout unless the buck island is expanded. |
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

- `RT8296AHZSP` source is the biggest assembly uncertainty. It may not be directly available in the public JLCPCB parts library.
- The JLC-native buck alternates are not drop-in design decisions. Each one requires datasheet, footprint, compensation, thermal, and layout review before replacing RT8296A.
- The current TE `C590854` M.2 connector footprint is useful, but production sourcing currently favors substituting JLC-native `C601195`; `C19188865` is paused due to key-gap mismatch.
- Local JLC/EasyEDA library data is now tracked in `PCIe_to_M2_JLC_LIBRARY_DATA_AUDIT.md`; do not treat live stock as locked until BOM/CPL upload.
- The compact `C3002639` inductor is a better layout fit, but exact height, pad geometry, and thermal current rating must be checked before footprint lock.
- The current candidate footprints are sizing aids, not supplier-verified production footprints.
- MLCC effective capacitance can be much lower under DC bias. Output transient behavior should be tested on the first prototype.
- Exact resistor/LED small-part C-numbers can be selected later during BOM upload because they do not drive layout as strongly as the buck IC, inductor, and power capacitors.

## 5. References

- RT8296A first-pass power design: `PCIe_to_M2_RT8296A_FIRST_PASS.md`
- Richtek official datasheet: https://www.richtek.com/assets/product_file/RT8296A/DS8296A-07.pdf
- DigiKey `RT8296AHZSP`: https://www.digikey.ca/en/products/detail/richtek-usa-inc/RT8296AHZSP/6676721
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
