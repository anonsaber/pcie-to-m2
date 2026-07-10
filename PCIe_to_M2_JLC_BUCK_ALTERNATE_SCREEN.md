# JLC-Native Buck Alternate Screen

This document screens JLCPCB-native 12 V to 3.3 V / 3 A buck regulator candidates against the current RT8296A electrical baseline.

It does not replace `PCIe_to_M2_RT8296A_FIRST_PASS.md`. It decides which JLC-native regulator deserves a full datasheet/footprint comparison first.

## 1. Baseline

Current electrical baseline:

- Richtek `RT8296AHZSP`
- 4.5 V to 23 V input class
- 3 A output class
- 340 kHz switching class
- SOP-8 / exposed-pad package class
- External compensation and soft-start already represented in the review PCB
- User has tested an RT8296AHZSP-based board as usable

Known problem:

- No public JLCPCB part page for `RT8296AHZSP` was found in this sourcing pass.
- If JLCPCB assembly must be clean, RT8296A becomes a sourcing exception unless JLC global sourcing, consignment, or hand assembly is accepted.

## 2. Candidate Screen

| Rank | Candidate | JLCPCB Part | Why It Matters | Concern |
| --- | --- | --- | --- | --- |
| 1 | Axelite `AX3484ESA` | `C211632` | JLCPCB-native 3 A / 4.75-23 V / about 350 kHz synchronous buck class with local EasyEDA data downloaded. Exposed-pad ESOP/SOP-8 class is close to the current layout intent. | Needs exact pinout, compensation, thermal, and footprint comparison before replacement. |
| 2 | Fitipower `FR8209SPCTR` | `C248609` | JLCPCB-native ESOP-8, 3 A, 4.5-23 V, local EasyEDA data downloaded, and practical footprint evidence exists. | 650 kHz and likely different compensation/external network direction; not a near drop-in for current RT8296A values. |
| 3 | MPS `MP2307DN-LF-P` | `C6306034` | MP2307-family 3 A / 23 V-class part with local EasyEDA data downloaded. | Related to the earlier MP2307 path, but it is a different C-number and must be checked as its own part. |
| 4 | MPS `MP2307DN-Z` | `C3040883` | JLCPCB page shows a 3 A / 4.75-23 V SOIC-8-EP buck candidate. | The EasyEDA download tool did not find this C-number in this pass, so it remains page-level evidence only. |
| 5 | Silergy `SY8253AIC` | `C207641` | JLCPCB-native TSOT-23-8, 3 A, 4.5-23 V, local EasyEDA data downloaded. | Smaller package is less friendly for thermal margin and hand inspection; lower priority for this compact but 3 A rail. |

## 3. Current Recommendation

Keep `RT8296AHZSP` as the electrical baseline for now, but make `AX3484ESA / C211632` the first practical JLC-native regulator to evaluate because both webpage data and local EasyEDA footprint data are available.

If `AX3484ESA` passes pinout, footprint, value, thermal, and layout checks, it is the most likely candidate to replace RT8296A for a cleaner JLCPCB-assembled BOM.

If `AX3484ESA` fails, evaluate `FR8209SPCTR / C248609` next. Keep the MP2307 family as a parallel source lead, especially `C6306034`, but do not use page-only `C3040883` as a footprint lock.

Do not switch to `SY8253AIC` before the exposed-pad ESOP/SOP-8 options are exhausted, because TSOT-23-8 gives less visual and thermal comfort for this 3 A rail.

## 4. Required Checks Before Any Regulator Change

1. Compare pin function order against current U1 nets: `BOOT`, `VIN`, `SW`, `GND`, `FB`, `COMP`, `EN`, `SS`, exposed pad.
2. Confirm package dimensions and exposed-pad land pattern against JLC/EasyEDA and manufacturer drawing.
3. Recalculate output voltage divider for 3.3 V.
4. Recheck compensation values for the selected `L1`, `CIN`, and `COUT`.
5. Recheck thermal behavior at about 9 W output and 3 A rail target.
6. Update schematic, PCB footprint, BOM, and power document together.

## 5. References

- Current RT8296A baseline: `PCIe_to_M2_RT8296A_FIRST_PASS.md`
- JLC sourcing audit: `PCIe_to_M2_JLC_SOURCING_AUDIT.md`
- JLC/EasyEDA local library data audit: `PCIe_to_M2_JLC_LIBRARY_DATA_AUDIT.md`
- JLCPCB `C3040883` / MPS `MP2307DN-Z`: https://jlcpcb.com/partdetail/Monolithic_PowerSystems-MP2307DNZ/C3040883
- JLCPCB `C6306034` / MPS `MP2307DN-LF-P`: https://jlcpcb.com/partdetail/7253335-MP2307DN_LFP/C6306034
- MP2307 public datasheet mirror: https://cdn-shop.adafruit.com/datasheets/MP2307_r1.9.pdf
- JLCPCB `C211632` / Axelite `AX3484ESA`: https://jlcpcb.com/partdetail/AxeliteTech-AX3484ESA/C211632
- AX3484 public datasheet mirror: https://www.micro-bridge.com/data/Axelite/AX3484.pdf
- JLCPCB `C248609` / Fitipower `FR8209SPCTR`: https://jlcpcb.com/partdetail/245222-FR8209SPCTR/C248609
- JLCPCB `C207641` / Silergy `SY8253AIC`: https://jlcpcb.com/partdetail/SilergyCorp-SY8253AIC/C207641
