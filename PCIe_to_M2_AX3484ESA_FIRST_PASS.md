# AX3484ESA First-Pass Power Design

This document provides a first-pass 12 V to 3.3 V / 3 A design target for the selected AX3484ESA / C211632 buck regulator.

It is not a final BOM. It is the starting point for the next schematic and layout pass. All values below must be verified against the AX3484 datasheet before production lock.

## 1. Decision

Use the Axelite `AX3484ESA` / JLCPCB `C211632` for the first prototype:

- Input: PCIe slot `+12V`.
- Output: module rail `+3V3`.
- Output target: `3.3 V / 3 A`.
- Switching frequency: `350 kHz` typical (from AX3484 datasheet).
- Package: ESOP-8 exposed pad.

| Ref | First-Pass Value | Notes |
| --- | --- | --- |
| `U1` | `AX3484ESA` / `C211632` | 3 A synchronous buck, ESOP-8 exposed pad |
| `L1` | `10 uH` | Must be shielded; saturation current should be comfortably above peak current |
| `CIN1`, `CIN2` | `10 uF / 50 V` each | Ceramic, close to IN/GND |
| `COUT1`, `COUT2` | `22 uF` each | Ceramic, voltage/package/DC-bias still to select |
| `RFB1` | `75 kOhm` (verify V_REF from AX3484 datasheet) | Top feedback resistor |
| `RFB2` | `24 kOhm` (verify V_REF from AX3484 datasheet) | Bottom feedback resistor |
| `RCOMP` | `13 kOhm` (verify from AX3484 datasheet) | Compensation resistor |
| `CCOMP` | `3.3 nF` (verify from AX3484 datasheet) | Compensation capacitor |
| `CP` | `DNP / open` | Optional COMP-to-GND capacitor, not placed unless stability review needs it |
| `CBS` | `0.1 uF` | BS to SW bootstrap capacitor |
| `CSS` | `0.1 uF` (verify from AX3484 datasheet) | Soft-start capacitor |
| `REN` | `100 kOhm` (verify EN threshold from AX3484 datasheet) | IN to EN for automatic startup |

## 2. First-Pass Calculations

For `VIN = 12 V`, `VOUT = 3.3 V`, `IOUT = 3 A`, `L = 10 uH`, and `fSW ~ 350 kHz`:

```text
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

Practical consequence:

- Pick an inductor with saturation current clearly above `3.34 A`.
- Prefer `>= 4.5 A` saturation current for first prototype margin.
- Prefer lower DCR because this board has little thermal headroom.
- Confirm the AX3484 upper-switch current limit from the datasheet.

## 3. Thermal Reality Check

At `3.3 V * 3 A`, output power is:

```text
POUT = 9.9 W
```

ESOP-8 exposed-pad thermal performance depends heavily on layout copper. The AX3484 datasheet thermal resistance must be checked against the target PCB stackup.

Approximate dissipation risk:

```text
If efficiency = 90%, loss ~= 9.9 * (1/0.90 - 1) = 1.1 W
If efficiency = 85%, loss ~= 9.9 * (1/0.85 - 1) = 1.75 W
```

This confirms the design direction is compact but thermally sensitive. The first prototype should include:

- Exposed-pad GND solder area under `U1`.
- Multiple thermal vias from exposed pad to the GND plane.
- Short, wide IN/GND and SW/L1/COUT loops.
- Enough +3.3 V copper area to avoid hot narrow traces.
- Full-load thermal test with the intended M.2 module.

## 4. Layout Constraints For The Next PCB Pass

Power-loop priorities:

1. Place `CIN1/CIN2` tight between `IN` and `GND`.
2. Keep `U1` exposed pad strongly tied to GND.
3. Keep `SW` copper compact: `U1 SW -> L1` only.
4. Place `CBS` directly between `BS` and `SW`.
5. Place `COUT1/COUT2` after `L1`, close to the output return.
6. Route feedback from the quiet +3.3 V output node, not from noisy SW copper.
7. Keep `FB`, `COMP`, and `SS` away from `SW`.
8. Keep the entire buck island away from REFCLK and PCIe differential pairs.

## 5. What Remains Open

- Exact `AX3484ESA` footprint must be verified against the Axelite package drawing and JLC/EasyEDA data.
- Feedback reference voltage must be read from AX3484 datasheet; current `75 kOhm / 24 kOhm` divider is from a previous baseline and may need adjustment.
- Compensation values must be recalculated from the AX3484 datasheet.
- EN threshold must be checked from AX3484 datasheet; `100 kOhm` pull-up to `IN` may need adjustment.
- Soft-start capacitance must be verified against AX3484 SS pin behavior.
- Inductor package, DCR, saturation current, and height are not locked.
- Capacitor package, voltage rating, dielectric, and DC-bias derating are not locked.
- Thermal performance must be measured on the first prototype.

## 6. References

- Local buck decision: `PCIe_to_M2_BUCK_DECISION.md`
- Local power budget: `PCIe_to_M2_POWER_BUDGET.md`
- JLCPCB `C211632` / Axelite `AX3484ESA`: https://jlcpcb.com/partdetail/AxeliteTech-AX3484ESA/C211632
- AX3484 public datasheet mirror: https://www.micro-bridge.com/data/Axelite/AX3484.pdf
- Local EasyEDA data: `datasheets/easyeda/C211632.bettereasy.json`
