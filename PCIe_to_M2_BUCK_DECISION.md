# Buck Regulator Decision

This document records the buck regulator decision for the first working prototype.

## Decision

- **Selected part: Axelite `AX3484ESA`, JLCPCB `C211632`.**
- Set the first-prototype M.2 +3.3 V rail budget to 3 A.

## Reasoning

- `AX3484ESA` is JLCPCB-native: EasyEDA symbol/footprint exists, SMT assembly supported, Economic/Standard PCBA listed.
- 3 A / 4.75–23 V / ~350 kHz synchronous buck, ESOP-8 exposed-pad package.
- 3 A target keeps inductor size, heat, compensation burden, output capacitance pressure, and layout difficulty compact.
- This better matches the compact reference adapter layout, while avoiding the large visible bulk capacitor that is intentionally excluded from this project.
- AX3484ESA is JLCPCB-native with full SMT assembly support, resolving the sourcing path within the same ESOP-8 pinout class.

## Scope Limit

The 3 A target is a lean first-prototype target. It should work for the tested use case and is acceptable for the user-confirmed M-key MT7916 direction as a prototype target, but it is not a universal guarantee for every high-power NVMe SSD or wireless module.

The intended M.2 MT7916 direction is about `9 W` maximum, `3 A` recommended, and `2.5 A` minimum. At 9 W / 3.3 V, the expected current is about `2.73 A`, so AX3484ESA at 3 A is a compact, reasonable first-prototype choice with limited margin. Full-load Wi-Fi transmit testing, startup testing, and regulator thermal checks are required before production confidence.

If later testing shows brownouts, hot operation, or instability under SSD write bursts or MT7916 transmit load, revisit the AX3484ESA values, layout, thermal copper, module selection, or operating assumptions.

## AX3484ESA Pin Intent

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

## Starting Values (must be verified against AX3484 datasheet)

The following values are first-pass starting points from the AX3484ESA pin-compatible class. They must be recalculated from the AX3484 datasheet before production lock:

- Inductor: `10 uH`
- Output capacitors: `22 uF x 2`
- Input capacitors: `10 uF / 50 V x 2` ceramic capacitors near IN/GND.
- Feedback divider: `75 kOhm` / `24 kOhm` (verify V_REF from AX3484 datasheet)
- Compensation: `13 kOhm` and `3.3 nF` (verify from AX3484 datasheet)
- Enable pull-up: `100 kOhm` from IN to EN (verify EN threshold from AX3484 datasheet)
- Bootstrap capacitor: `0.1 uF` from BS to SW
- Soft-start: `0.1 uF` on `SS` (verify from AX3484 datasheet)

## PCB Review Placement

The review PCB includes placement placeholders for:

- `U1` AX3484ESA review footprint.
- `L1`, `CIN1`, `CIN2`, `COUT1`, `COUT2`.
- `RFB1`, `RFB2`.
- `CBS`, `CSS`, `REN`, `RCOMP`, `CCOMP`.

The first-pass value and thermal/ripple check is now tracked in `PCIe_to_M2_AX3484ESA_FIRST_PASS.md`.

## Sources

- Project reference matrix: `PCIe_to_M2_REFERENCES.md`
- Power budget interpretation: `PCIe_to_M2_POWER_BUDGET.md`
- AX3484ESA first-pass design check: `PCIe_to_M2_AX3484ESA_FIRST_PASS.md`
- JLCPCB `C211632` / Axelite `AX3484ESA`: https://jlcpcb.com/partdetail/AxeliteTech-AX3484ESA/C211632
- AX3484 public datasheet mirror: https://www.micro-bridge.com/data/Axelite/AX3484.pdf
- Local EasyEDA data: `datasheets/easyeda/C211632.bettereasy.json`
- Example M.2 MT7916-family power reference: https://asiarf.com/product/wi-fi-6e-m-2-ae-key-module-mt7916-aw7916-aed/
