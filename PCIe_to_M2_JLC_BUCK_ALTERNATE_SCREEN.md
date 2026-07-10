# JLC-Native Buck Regulator Selection

This document records the final JLCPCB-native buck regulator selection for the 12 V to 3.3 V / 3 A rail.

## 1. Decision

**Selected: Axelite `AX3484ESA`, JLCPCB `C211632`.**

- JLCPCB-native 3 A / 4.75-23 V / ~350 kHz synchronous buck, ESOP-8 exposed-pad class.
- EasyEDA symbol/footprint library available, SMT assembly supported, Economic/Standard PCBA.
- Pinout confirmed compatible with existing U1 review footprint: BS(1), IN(2), SW(3), GND(4), FB(5), COMP(6), EN(7), SS(8), EP(GND).
- Resolves the sourcing gap of the earlier baseline which had no public JLCPCB part page.

## 2. Pin Compatibility Confirmation

| Pin | AX3484ESA | Net / Function |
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

## 3. Fallback Candidates

If AX3484ESA / C211632 fails availability or electrical checks, the following JLC-native candidates are available as fallbacks (in order):

| Rank | Candidate | JLCPCB Part | Package | Key Concern |
| --- | --- | --- | --- | --- |
| 1 | Fitipower `FR8209SPCTR` | `C248609` | ESOP-8 | 650 kHz, different compensation; needs independent value check. |
| 2 | MPS `MP2307DN-LF-P` | `C6306034` | ESOP-8 | MP2307 family; local EasyEDA data available. |
| 3 | Silergy `SY8253AIC` | `C207641` | TSOT-23-8 | Smaller package, less thermal comfort for 3 A rail. |

Each fallback requires its own independent datasheet, footprint, compensation, and thermal review before adoption.

## 4. Required Checks Before Production Lock

1. Verify feedback reference voltage (V_REF) from AX3484 datasheet; recalculate `RFB1`/`RFB2` divider.
2. Recalculate compensation values (`RCOMP`, `CCOMP`) from AX3484 datasheet using the selected inductor and capacitors.
3. Verify EN threshold and adjust `REN` if needed.
4. Verify soft-start timing from AX3484 datasheet.
5. Confirm package dimensions and exposed-pad land pattern against JLC/EasyEDA and the Axelite drawing.
6. Recheck thermal behavior at about 9 W output and 3 A rail target.
7. Update schematic, PCB footprint, BOM, and power document together.

## 5. References

- AX3484ESA first-pass power design: `PCIe_to_M2_AX3484ESA_FIRST_PASS.md`
- JLC sourcing audit: `PCIe_to_M2_JLC_SOURCING_AUDIT.md`
- JLC/EasyEDA local library data audit: `PCIe_to_M2_JLC_LIBRARY_DATA_AUDIT.md`
- JLCPCB `C211632` / Axelite `AX3484ESA`: https://jlcpcb.com/partdetail/AxeliteTech-AX3484ESA/C211632
- AX3484 public datasheet mirror: https://www.micro-bridge.com/data/Axelite/AX3484.pdf
- Local EasyEDA data: `datasheets/easyeda/C211632.bettereasy.json`
