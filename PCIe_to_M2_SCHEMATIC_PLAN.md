# Symbol-Level Schematic Plan

This document defines the next schematic implementation pass.

The current KiCad schematic is still a review block diagram. The next pass should replace it with actual symbols, nets, and values while preserving the board-level decisions already made.

## 1. Schematic Authorities

- Requirements: `PCIe_to_M2_REQUIREMENTS.md`
- Pin mapping: `PCIe_to_M2_PINMAP.md`
- Power budget: `PCIe_to_M2_POWER_BUDGET.md`
- Buck decision: `PCIe_to_M2_BUCK_DECISION.md`
- RT8296A first-pass values: `PCIe_to_M2_RT8296A_FIRST_PASS.md`
- First-pass BOM candidates: `PCIe_to_M2_BOM_CANDIDATES.md`
- JLC-first sourcing audit: `PCIe_to_M2_JLC_SOURCING_AUDIT.md`
- JLC/EasyEDA library data audit: `PCIe_to_M2_JLC_LIBRARY_DATA_AUDIT.md`
- JLC M.2 socket alternate screen: `PCIe_to_M2_JLC_M2_SOCKET_ALTERNATE_SCREEN.md`
- Component direction: `PCIe_to_M2_COMPONENTS.md`

## 2. Symbols To Create Or Place

| Ref | Function | Symbol Direction | Footprint Direction |
| --- | --- | --- | --- |
| `J1` | PCIe x8-mechanical / x4-active edge connector | Custom or generic connector symbol with active x4 pins only | Final active x4 edge-finger geometry on an x8-length mechanical `Connector_PCBEdge`, aligned to `PCIe_to_M2_J1_EDGE_FINGER_AUDIT.md` |
| `J2` | M.2 M-key socket | 75-position M.2 socket symbol, with 67 electrical pads and shield/mechanical pads | `Production:UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195` candidate |
| `U1` | 12 V to 3.3 V buck | RT8296A/RT8296AHZSP symbol unless JLC-native regulator is selected | Verified footprint for selected regulator |
| `L1` | Buck inductor | Inductor | Shielded power inductor, value starts at `10 uH` |
| `CIN1`, `CIN2` | Buck input caps | Capacitors | Ceramic caps near VIN/GND, start at `10 uF / 50 V x2` |
| `COUT1`, `COUT2` | Buck output caps | Capacitors | Output caps near inductor/output, start at `22 uF x2` |
| `RFB1`, `RFB2` | Feedback divider | Resistors | Start at `75 kOhm` / `24 kOhm` |
| `RCOMP`, `CCOMP` | Compensation network | Resistor/capacitor | Start at `13 kOhm` and `3.3 nF` |
| `CBOOT` | Bootstrap cap | Capacitor | Start at `0.1 uF`, BOOT to SW |
| `CSS` | Soft-start cap | Capacitor | Start at `0.1 uF`, SS to GND |
| `REN` | Enable pull-up | Resistor | Start at `100 kOhm`, VIN to EN |
| `CP` | Optional compensation capacitor | DNP / not placed initially | Leave open unless exact L/C stability review needs it |
| `R_PEDET` | PEDET strap | Resistor | Value TBD from M.2 Socket 3 requirement |
| `D_ACT`, `R_ACT` | Activity LED | LED + resistor | DAS/DSS# activity indicator |
| `H3` | M.2 standoff | Mechanical grounded mounting point | Grounded M2 standoff pad |

## 3. Required Net Groups

### PCIe High-Speed

- `PET0_P`, `PET0_N`
- `PER0_P`, `PER0_N`
- `PET1_P`, `PET1_N`
- `PER1_P`, `PER1_N`
- `PET2_P`, `PET2_N`
- `PER2_P`, `PER2_N`
- `PET3_P`, `PET3_N`
- `PER3_P`, `PER3_N`
- `REFCLK_P`, `REFCLK_N`

All four lanes stay in the schematic and PCB even if a particular installed module uses fewer lanes.

### Sideband

- `PERST#`
- `CLKREQ#`
- `PEWAKE#`
- `PEDET`
- `DAS_DSS#`
- `PRSNT#`

Do not add USB, Bluetooth, UART, SMBus, redriver, retimer, or bifurcation logic in this pass.

### Power

- `+12V`
- `+3V3`
- `PCIE_3V3_SLOT`
- `GND`
- Buck local nets: `SW`, `BOOT`, `FB`, `COMP`, `COMP_RC`, `EN`, `SS`

## 4. Power Schematic Rules

- Main M.2 module power comes from on-board `+3V3`, not from PCIe slot `PCIE_3V3_SLOT`.
- `PCIE_3V3_SLOT` may only be used for sideband/sense needs after explicit review.
- The +3.3 V rail target remains `3 A` for the first prototype.
- The intended M.2 MT7916 direction is treated as about `9 W` maximum, `3 A` recommended, and `2.5 A` minimum reference.
- RT8296A compensation and stability must be checked after exact inductor and capacitor parts are selected.
- RT8296A first-pass values come from `PCIe_to_M2_RT8296A_FIRST_PASS.md`; first-pass part candidates come from `PCIe_to_M2_BOM_CANDIDATES.md`. They are schematic/layout starting points, not final JLC/LCSC BOM locks.
- If JLCPCB assembly without exceptions becomes mandatory, compare JLC-native buck alternates in `PCIe_to_M2_JLC_SOURCING_AUDIT.md` and `PCIe_to_M2_JLC_LIBRARY_DATA_AUDIT.md` before symbol-level schematic lock, starting with `AX3484ESA / C211632`.

## 5. First Symbol-Level Acceptance Checks

- ERC runs without errors after symbols and power flags are placed.
- Every high-speed pair in `PCIe_to_M2_PINMAP.md` appears in the schematic.
- `J2` uses the production-candidate footprint property, with BOM-lock warning retained in documentation.
- `J2` BOM warning includes the placed `C601195` JLC BOM/CPL acceptance need, the `C590854` fallback stock risk, and the `C19188865` key-gap mismatch pause.
- RT8296A pins match `PCIe_to_M2_BUCK_DECISION.md`, unless a JLC-native regulator is deliberately selected.
- No accidental USB/Bluetooth/SMBus support is implied.
- `+3V3` rail labeling says module rail, not SSD-only rail.
