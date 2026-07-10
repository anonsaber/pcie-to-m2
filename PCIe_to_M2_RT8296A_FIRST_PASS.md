# RT8296A First-Pass Power Design

This document turns the RT8296A direction into a first-pass 12 V to 3.3 V / 3 A design target.

It is not a final BOM. It is the starting point for the next schematic and layout pass.

## 1. Decision

Use the Richtek `RT8296AHZSP` direction for the first prototype:

- Input: PCIe slot `+12V`.
- Output: module rail `+3V3`.
- Output target: `3.3 V / 3 A`.
- Switching frequency: `340 kHz` typical.
- Package: SOP-8 exposed pad.

The official Richtek RT8296A typical 3.3 V / 3 A application uses the same core values we already placed as review intent:

| Ref | First-Pass Value | Notes |
| --- | --- | --- |
| `U1` | `RT8296AHZSP` | 3 A synchronous buck, SOP-8 exposed pad |
| `L1` | `10 uH` | Must be shielded; saturation current should be comfortably above peak current |
| `CIN1`, `CIN2` | `10 uF / 50 V` each | Ceramic, close to VIN/GND |
| `COUT1`, `COUT2` | `22 uF` each | Ceramic, voltage/package/DC-bias still to select |
| `RFB1` | `75 kOhm` | Top feedback resistor |
| `RFB2` | `24 kOhm` | Bottom feedback resistor |
| `RCOMP` | `13 kOhm` | Compensation resistor |
| `CCOMP` | `3.3 nF` | Compensation capacitor |
| `CP` | `DNP / open` | Optional COMP-to-GND capacitor, not placed in current review layout |
| `CBOOT` | `0.1 uF` | BOOT to SW |
| `CSS` | `0.1 uF` | Soft-start; datasheet says this sets about `13.5 ms` |
| `REN` | `100 kOhm` | VIN to EN for automatic startup |

## 2. First-Pass Calculations

For `VIN = 12 V`, `VOUT = 3.3 V`, `IOUT = 3 A`, `L = 10 uH`, and `fSW = 340 kHz`:

```text
Duty estimate = VOUT / VIN = 3.3 / 12 = 0.275

Inductor ripple current:
Delta_IL = (VIN - VOUT) * Duty / (L * fSW)
         = (12 - 3.3) * 0.275 / (10 uH * 340 kHz)
         = about 0.70 A peak-to-peak

Inductor peak current:
I_peak = IOUT + Delta_IL / 2
       = 3.0 + 0.70 / 2
       = about 3.35 A
```

Practical consequence:

- Pick an inductor with saturation current clearly above `3.35 A`.
- Prefer `>= 4.5 A` saturation current for first prototype margin.
- Prefer lower DCR because this board has little thermal headroom.
- The regulator's upper-switch current limit has a `3.8 A` minimum in the datasheet, so the `3 A` design point is plausible but not roomy.

## 3. Thermal Reality Check

At `3.3 V * 3 A`, output power is:

```text
POUT = 9.9 W
```

The RT8296A datasheet lists SOP-8 exposed-pad thermal resistance around `75 C/W` on a high-effective-thermal-conductivity four-layer test board. That means layout copper matters.

Approximate dissipation risk:

```text
If efficiency = 90%, loss ~= 9.9 * (1/0.90 - 1) = 1.1 W
If efficiency = 85%, loss ~= 9.9 * (1/0.85 - 1) = 1.75 W
```

This confirms the design direction is compact but thermally sensitive. The first prototype should include:

- Exposed-pad GND solder area under `U1`.
- Multiple thermal vias from exposed pad to the GND plane.
- Short, wide VIN/GND and SW/L1/COUT loops.
- Enough +3.3 V copper area to avoid hot narrow traces.
- Full-load thermal test with the intended M.2 module.

## 4. Layout Constraints For The Next PCB Pass

Power-loop priorities:

1. Place `CIN1/CIN2` tight between `VIN` and `GND`.
2. Keep `U1` exposed pad strongly tied to GND.
3. Keep `SW` copper compact: `U1 SW -> L1` only.
4. Place `CBOOT` directly between `BOOT` and `SW`.
5. Place `COUT1/COUT2` after `L1`, close to the output return.
6. Route feedback from the quiet +3.3 V output node, not from noisy SW copper.
7. Keep `FB`, `COMP`, and `SS` away from `SW`.
8. Keep the entire buck island away from REFCLK and PCIe differential pairs.

## 5. What Remains Open

- Exact `RT8296AHZSP` footprint must be verified against the Richtek package drawing and JLC/LCSC component.
- Exact LCSC/JLC part numbers are not selected.
- Inductor package, DCR, saturation current, and height are not locked.
- Capacitor package, voltage rating, dielectric, and DC-bias derating are not locked.
- Compensation should be rechecked after exact L/C parts are chosen.
- Thermal performance must be measured on the first prototype.

## 6. References

- Local buck decision: `PCIe_to_M2_BUCK_DECISION.md`
- Local power budget: `PCIe_to_M2_POWER_BUDGET.md`
- Richtek RT8296A datasheet: `datasheets/richtek/RT8296A_DS8296A-07.pdf`
- Richtek RT8296A official datasheet URL: https://www.richtek.com/assets/product_file/RT8296A/DS8296A-07.pdf
