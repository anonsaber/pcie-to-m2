# Buck Regulator Decision

This document records the current power-stage direction for the first working prototype.

## Decision

- Prefer `RT8296AHZSP` for the first working prototype.
- Set the first-prototype M.2 +3.3 V rail budget to 3 A.

## Reasoning

- The user has tested an `RT8296AHZSP`-based board as usable.
- Richtek's own RT8296AHZSP evaluation-board documentation uses 12 V input, 3.3 V output, and 3 A maximum output current.
- A 3 A target should reduce inductor size, heat, compensation burden, output capacitance pressure, and layout difficulty.
- This better matches the compact reference adapter layout, while avoiding the large visible bulk capacitor that is intentionally excluded from this project.

## Scope Limit

The 3 A target is a lean first-prototype target. It should work for the tested use case and is acceptable for the user-confirmed M-key MT7916 direction as a prototype target, but it is not a universal guarantee for every high-power NVMe SSD or wireless module.

The corrected MT7916 power direction is: the earlier higher-current reference came from a different module form factor, while M.2 MT7916-class references and the user's intended module direction are closer to about `9 W` maximum, `3 A` recommended, and `2.5 A` minimum. At 9 W / 3.3 V, the expected current is about `2.73 A`, so RT8296AHZSP at 3 A is a compact, reasonable first-prototype choice with limited margin. Full-load Wi-Fi transmit testing, startup testing, and regulator thermal checks are required before production confidence.

If later testing shows brownouts, hot operation, or instability under SSD write bursts or MT7916 transmit load, revisit the RT8296A values, layout, thermal copper, module selection, or operating assumptions.

## RT8296A Pin Intent

| Pin | Name | Review Net / Function |
| --- | --- | --- |
| 1 | `BOOT` | Bootstrap capacitor to `SW` |
| 2 | `VIN` | `+12V` input |
| 3 | `SW` | Switching node to inductor |
| 4 | `GND` | Ground |
| 5 | `FB` | Feedback divider |
| 6 | `COMP` | Compensation network |
| 7 | `EN` | Enable pull-up / control |
| 8 | `SS` | Soft-start capacitor |
| EP | `GND` | Exposed pad to ground copper and thermal vias |

## Starting Values To Review

From the Richtek RT8296A 3.3 V application example:

- Inductor: `10 uH`
- Output capacitors: `22 uF x 2`
- Input capacitors: `10 uF / 50 V x 2` ceramic capacitors near VIN/GND as a review starting point.
- Feedback divider: `75 kOhm` / `24 kOhm`
- Compensation: `13 kOhm` and `3.3 nF`, with optional extra capacitor depending on transient/stability check.
- Enable pull-up: `100 kOhm` from VIN to EN.
- Bootstrap capacitor: `0.1 uF` from BOOT to SW.
- Soft-start: `0.1 uF` on `SS` as a review starting point; final value still needs review.

## PCB Review Placement

The review PCB now includes placement placeholders for:

- `U1` RT8296AHZSP review footprint.
- `L1`, `CIN1`, `CIN2`, `COUT1`, `COUT2`.
- `RFB1`, `RFB2`.
- `CBOOT`, `CSS`, `REN`, `RCOMP`, `CCOMP`.

These are still review placeholders, not production-locked JLCPCB part numbers.

The first-pass value and thermal/ripple check is now tracked in `PCIe_to_M2_RT8296A_FIRST_PASS.md`.

## Sources

- Project reference matrix: `PCIe_to_M2_REFERENCES.md`
- Power budget interpretation: `PCIe_to_M2_POWER_BUDGET.md`
- First-pass RT8296A design check: `PCIe_to_M2_RT8296A_FIRST_PASS.md`
- Richtek RT8296A datasheet: https://www.richtek.com/assets/product_file/RT8296A/DS8296A-07.pdf
- Richtek RT8296AHZSP evaluation board: https://www.richtek.com/m/Design%20Support/Reference%20Design/UG8296AHZSP?sc_lang=en
- Example M.2 MT7916-family power reference: https://asiarf.com/product/wi-fi-6e-m-2-ae-key-module-mt7916-aw7916-aed/
