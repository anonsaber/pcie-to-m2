# JLC-First Sourcing Audit

This document records the sourcing rule requested by the user:

Prefer JLCPCB / LCSC parts that have usable JLCPCB/LCSC pages, EasyEDA libraries, datasheets, and SMT assembly support. Use Taobao, independent distributors, consignment, or hand assembly only when a critical part cannot be sourced or assembled through JLCPCB/LCSC with acceptable risk.

This is not a final BOM. It is the sourcing authority for the next BOM and footprint pass.

## 1. Sourcing Priority

| Tier | Meaning | Use In This Project |
| --- | --- | --- |
| Tier 1 | JLCPCB part page exists, EasyEDA symbol/footprint exists, SMT assembly supported, PCBA type listed | Preferred for production-candidate parts. |
| Tier 2 | LCSC part page exists, EasyEDA model exists, stock or RFQ path exists | Acceptable, especially for connectors and passives, but recheck stock during BOM upload. |
| Tier 3 | JLC global sourcing, consignment, Taobao, DigiKey, or hand assembly | Exception path only; must have a reason and explicit risk note. |

## 2. Current Audit Summary

| Function | Current Direction | JLC/LCSC Status | Decision |
| --- | --- | --- | --- |
| M.2 socket `J2` | UMAX `91302-42-067RDM`, JLCPCB `C601195` | JLCPCB page shows 4.2 mm, 67P, female M.2-M key, EasyEDA library, SMT assembly, and Economic/Standard PCBA. Local EasyEDA data and the UMAX/JLC drawing have been downloaded. | Placed as PCB `J2`; DRC-clean after pad-orientation and silkscreen cleanup. Verify pin-1/front-side insertion and JLC BOM/CPL acceptance before BOM lock. |
| M.2 socket fallback | TE `1-2199230-5`, LCSC `C590854` | LCSC/EasyEDA data exists and matches M-key/67P/4.2 mm direction, but local metadata shows stock risk | Keep as a known geometry fallback, not the preferred JLC-first production path. |
| M.2 socket paused lead | SOFNG `PCIE-67P42H`, JLCPCB `C19188865` | JLCPCB page shows 4.2 mm, 67P, female M.2-M key, EasyEDA library, SMT assembly, and Economic/Standard PCBA. Local EasyEDA data has been downloaded. | Pause because downloaded footprint misses pads `12-19` instead of the current M-key gap `59-66`. |
| Buck `U1` | Richtek `RT8296AHZSP` | Electrically tested by user and documented by Richtek, but no public JLCPCB part page has been found in this pass | Keep as electrical baseline; treat as sourcing exception unless JLC global sourcing/consignment is acceptable. |
| Buck alternate | MPS `MP2307DN-Z`, JLCPCB `C3040883` | JLCPCB page shows SOIC-8-EP, 3 A, 4.75 V to 23 V, EasyEDA library, SMT assembly, Economic/Standard PCBA, but the EasyEDA download tool did not find this C-number in this pass | Keep as page-level sourcing lead; do not footprint-lock from this C-number yet. |
| Buck alternate | MPS `MP2307DN-LF-P`, JLCPCB `C6306034` | JLCPCB page shows an MP2307 family 3 A / 23 V-class part, and local EasyEDA data has been downloaded | Use as the MP2307 family footprint/data candidate if the MP2307 path remains attractive. |
| Buck alternate | Axelite `AX3484ESA`, JLCPCB `C211632` | JLCPCB page shows SOP/ESOP-8 exposed-pad class, 3 A, 4.75 V to 23 V, 350 kHz, EasyEDA library, SMT assembly, Economic/Standard PCBA. Local EasyEDA data has been downloaded. | Strong JLC-native alternate; now the first practical footprint-data candidate to compare against RT8296A. |
| Buck alternate | Fitipower `FR8209SPCTR`, JLCPCB `C248609` | JLCPCB page shows ESOP-8, 3 A, 4.5 V to 23 V, 650 kHz, EasyEDA library, SMT assembly, Economic/Standard PCBA. Local EasyEDA data has been downloaded. | Viable alternate, but switching frequency and external values may differ from RT8296A. |
| Buck alternate | Silergy `SY8253AIC`, JLCPCB `C207641` | JLCPCB page shows TSOT-23-8, 3 A, 4.5 V to 23 V, 500 kHz, EasyEDA library, SMT assembly, Economic/Standard PCBA. Local EasyEDA data has been downloaded. | Smaller package may be harder thermally; evaluate only if space or sourcing drives it. |
| Buck inductor `L1` | CENKER `CKST0603-10uH/M`, JLCPCB `C3002639` | JLCPCB part page, EasyEDA library, SMT assembly, Economic/Standard PCBA, 10 uH, 4 A rating, 5 A saturation | Preferred JLC-native candidate. |
| Input caps `CIN1/CIN2` | CCTC `TCC1206X7R106K500HT`, LCSC `C5449000` | LCSC page shows EasyEDA model, 1206, 10 uF, 50 V, X7R, in stock | Preferred candidate, still verify DC bias. |
| Output caps `COUT1/COUT2` | FH `0805X226M160NT`, LCSC `C129302` | LCSC page shows EasyEDA model, 0805, 22 uF, 16 V, X5R, in stock | Preferred candidate, still verify DC bias and transient behavior. |
| Small caps | `C14663`, `C1613` | JLCPCB pages show Basic, EasyEDA libraries, SMT assembly, Economic/Standard PCBA | Good JLC-native/default choices. |
| Small resistors and LED | TBD | Should be picked from JLC Basic or Extended parts during BOM upload | Open; use JLC parts first. |

## 3. Immediate Design Consequences

- Do not lock `J2` for production until the placed JLC-native `C601195` footprint is accepted by JLC BOM/CPL preview and pin-1/front-side insertion is confirmed.
- Do not replace RT8296A in the schematic yet. First compare `AX3484ESA`, then `FR8209SPCTR`, then the MP2307-family candidates against the RT8296A first-pass circuit.
- The JLC/EasyEDA library data audit is tracked in `PCIe_to_M2_JLC_LIBRARY_DATA_AUDIT.md`.
- The J2 socket screen and overlay audit are tracked in `PCIe_to_M2_JLC_M2_SOCKET_ALTERNATE_SCREEN.md` and `PCIe_to_M2_JLC_M2_SOCKET_OVERLAY_AUDIT.md`; `C601195` is now the placed JLC-native socket candidate.
- The first buck screen is tracked in `PCIe_to_M2_JLC_BUCK_ALTERNATE_SCREEN.md`; after local data download, `AX3484ESA / C211632` and `FR8209SPCTR / C248609` have stronger footprint-data evidence than page-only `C3040883`.
- For the next footprint pass, prioritize JLC BOM/CPL preview acceptance for `C601195` and then buck footprints for `C211632` and `C248609`.
- Existing JLC-friendly passives and inductor can stay as the primary direction unless footprint or thermal checks fail.

## 4. Next Audit Steps

1. Confirm the placed `C601195` footprint against JLC BOM/CPL preview, pin-1/front-side insertion, shield tabs, locating posts, and 2280 card insertion geometry.
2. Compare `AX3484ESA`, `FR8209SPCTR`, and MP2307-family datasheet circuits against the current RT8296A values.
3. If a JLC-native buck is selected, update `PCIe_to_M2_RT8296A_FIRST_PASS.md` into a regulator-neutral power design or create a new regulator-specific first-pass document.
4. Pick small resistors and the activity LED from JLC Basic or Economic/Standard-supported parts during BOM/CPL preparation.

## 5. References

- JLCPCB `C601195` UMAX M.2 socket: https://jlcpcb.com/partdetail/UMAX-91302_42067RDM/C601195
- JLCPCB `C19188865` SOFNG M.2 socket: https://jlcpcb.com/partdetail/SOFNG-PCIE67P42H/C19188865
- LCSC `C590854` TE M.2 socket: https://www.lcsc.com/product-detail/C590854.html
- JLCPCB `C3040883` MPS `MP2307DN-Z`: https://jlcpcb.com/partdetail/Monolithic_PowerSystems-MP2307DNZ/C3040883
- JLCPCB `C211632` Axelite `AX3484ESA`: https://jlcpcb.com/partdetail/AxeliteTech-AX3484ESA/C211632
- JLCPCB `C248609` Fitipower `FR8209SPCTR`: https://jlcpcb.com/partdetail/245222-FR8209SPCTR/C248609
- JLCPCB `C207641` Silergy `SY8253AIC`: https://jlcpcb.com/partdetail/SilergyCorp-SY8253AIC/C207641
- JLCPCB `C6306034` MPS `MP2307DN-LF-P`: https://jlcpcb.com/partdetail/7253335-MP2307DN_LFP/C6306034
- JLCPCB `C3002639` inductor: https://jlcpcb.com/partdetail/Cenker-CKST0603_10uHM/C3002639
- LCSC `C5449000` input capacitor: https://www.lcsc.com/product-detail/C5449000.html
- LCSC `C129302` output capacitor: https://www.lcsc.com/product-detail/C129302.html
- JLC-native buck alternate screen: `PCIe_to_M2_JLC_BUCK_ALTERNATE_SCREEN.md`
- JLC/EasyEDA local library data audit: `PCIe_to_M2_JLC_LIBRARY_DATA_AUDIT.md`
- JLC M.2 socket alternate screen: `PCIe_to_M2_JLC_M2_SOCKET_ALTERNATE_SCREEN.md`
- JLC M.2 socket overlay audit: `PCIe_to_M2_JLC_M2_SOCKET_OVERLAY_AUDIT.md`
