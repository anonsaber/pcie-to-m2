# Hand-Assembly Manual (`PCIe_to_M2`, Route B Backup)

Applies to `PCIe_to_M2_readonly_baseline/pcb/PCIe_to_M2.epcb2` (Top side only: **21 fitted references**, 0 bottom-side components). Before starting, gather the bare PCB, this manual, the three assembly drawings below, original component packaging, and build **one first-article board first**.

- [Board Overview](../assets/assembly/PCIe_to_M2_HAND_ASSEMBLY_OVERVIEW.svg)
- [Power & LED Detail](../assets/assembly/PCIe_to_M2_HAND_ASSEMBLY_POWER_DETAIL.svg)
- [M.2 Socket & Decoupling Detail](../assets/assembly/PCIe_to_M2_HAND_ASSEMBLY_CONNECTOR_DETAIL.svg)

## 1. Orientation, Non-Fitted Items & `CP` Rule

- Orient Top side with `J2` (M.2 socket) at upper-left and `J1` (PCIe gold fingers) along the bottom edge. Blue numbered callouts on the drawings match column `#` below; silkscreen labels may be omitted where tight—always use the drawings.
- **Do not solder or populate**: `J1` (PCB edge fingers — mask off from paste, flux, tools, and hot air), `H3–H7` (mounting/locating holes).
- **Strict `CP` / DNP rule**: Legacy optional capacitor `CP` is completely removed from schematic, PCB, BOM, and CPL. Never purchase, fit, or bodge-wire `CP`. Stop and ask if any kit or note conflicts.

## 2. Minimum Equipment

ESD workstation, fine tweezers, no-clean flux, microscope for `0.5 mm` pitch inspection, stencil + solder paste (or controlled dispensing), temperature-controlled reflow/hot-plate/hot-air station, fine-tip soldering iron (touch-up only), DMM, and current-limited `12 V` bench supply. **A hand iron alone cannot solder `U1` (`SOP-8-EP` exposed thermal pad).**

## 3. Component Placement Table (21 Fitted References)

> Verified programmatically against PCB & LCSC C-numbers by `tools/generate_hand_assembly_drawings.py`.

| # | Ref | Part / Value | LCSC | Qty | Polarity & Soldering Notes |
| ---: | --- | --- | --- | ---: | --- |
| 1 | `REN1` | 100 kΩ, 1%, 0603 | `C25803` | 1 | Non-polarized |
| 2 | `COUT1` | 22 µF, 16 V, X5R, 0805 | `C76637` | 1 | Non-polarized MLCC |
| 3 | `COUT2` | 22 µF, 16 V, X5R, 0805 | `C76637` | 1 | Non-polarized MLCC |
| 4 | `L1` | 6.8 µH, 5.0 A / 7.0 A Isat, `CKST0605` | `C3002649` | 1 | Non-polarized; full fillets, sit flat (max `7.5×6.6×5.0 mm`) |
| 5 | `RPEDET1` | 4.7 kΩ, 1%, 0603 | `C23162` | 1 | Non-polarized; mandatory platform PEDET pull-up |
| 6 | `CBOOT1` | 100 nF, 50 V, X7R, 0603 | `C282519` | 1 | Non-polarized |
| 7 | `CSS1` | 100 nF, 50 V, X7R, 0603 | `C282519` | 1 | Non-polarized |
| 8 | `U1` | Richtek `RT8296AHZSP`, `SOP-8-EP` | `C259730` | 1 | **Polarized**: Pin 1 upper-left in Top view; bottom EP (pin 9) must solder to GND |
| 9 | `CCOMP1` | 3.3 nF, 50 V, X7R, 0603 | `C1613` | 1 | Non-polarized; do not swap with 100 nF |
| 10 | `RCOMP1` | 13 kΩ, 1%, 0603 | `C22797` | 1 | Non-polarized |
| 11 | `CIN1` | 10 µF, 50 V, X7R, 1206 | `C5449000` | 1 | Non-polarized MLCC |
| 12 | `CIN2` | 10 µF, 50 V, X7R, 1206 | `C5449000` | 1 | Non-polarized MLCC |
| 13 | `RFB1` | 75 kΩ, 1%, 0603 | `C23242` | 1 | Non-polarized; do not swap with `RFB2` |
| 14 | `RFB2` | 24 kΩ, 1%, 0603 | `C23352` | 1 | Non-polarized; do not swap with `RFB1` |
| 15 | `RACT1` | 2.2 kΩ, 0603 | `C4190` | 1 | Non-polarized |
| 16 | `DACT1` | NationStar `NCD0603G1` Green LED, 0603 | `C84267` | 1 | **Polarized**: Pin 2 (anode) left toward `RACT1`; Pin 1 (cathode) right |
| 17 | `J2` | UMAX `91302-42-067RDM`, M.2 M-Key 67P, 4.2 mm | `C601195` | 1 | **Polarized**: Slot opens RIGHT toward `H3`; Pin 1 at top of detail view; seat pegs in `H6`/`H7` |
| 18 | `C1` | 22 µF, 16 V, X5R, 0805 | `C76637` | 1 | Non-polarized MLCC |
| 19 | `C2` | 22 µF, 16 V, X5R, 0805 | `C76637` | 1 | Non-polarized MLCC |
| 20 | `C3` | 100 nF, 50 V, X7R, 0603 | `C282519` | 1 | Non-polarized |
| 21 | `C4` | 100 nF, 50 V, X7R, 0603 | `C282519` | 1 | Non-polarized |

Total per board: `1× J2 + 1× U1 + 1× L1 + 18× R/C/LED = 21` parts. Verify every single ref—never rely on total count alone.

## 4. Assembly, Inspection & First Power-Up

1. **Build 1 first-article board only**; keep remaining boards bare until §4.4 passes.
2. **Place & reflow**: Mask `J1` gold fingers. Place passives (`0603/0805/1206`) → `U1` (controlled paste on EP) → `L1` → `J2` (seat locating pegs in `H6`/`H7`, flush body, opening RIGHT). Reflow per actual solder paste datasheet profile.
3. **Microscope & unpowered DMM check**:
   - Confirm all 21 refs, `U1` pin-1/EP wetting, `J2` flat seating and bridge-free `0.5 mm` pins, `DACT1` polarity, clean/unscratched `J1` fingers, and no `CP`.
   - Confirm `+12V`–GND and `+3V3`–GND are not shorted (charging rise is normal; sustained near-zero Ω is a hard stop). Confirm `U1` EP continuity to GND.
4. **First power-up (NO M.2 card, NO host PCIe slot)**:
   - Apply `12 V` with `0.1 A` current limit; abort immediately on overcurrent, smoke, or rapid `U1`/`L1` heating.
   - Verify `+3V3` regulates cleanly near `3.3 V` (abort if `< 3.2 V`, `> 3.4 V`, or oscillating).
   - Complete staged load & thermal checks (`0.5 / 1 / 2 / 3 A`) per `docs/production/JLC_ORDER_CHECKLIST.md` §3 and `docs/OPEN_GAPS.md` before inserting any M.2 card or host slot.

## 5. Per-Board Sign-Off Log

| Board # | 21 Refs | `U1` Pin1/EP | `J2` Pitch/Fit | `DACT1` Pol | `J1` Clean | 12V-GND | 3V3-GND | 3.3 V No-Load | Inspector / Date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD |
| 2 | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD |
| 3 | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD |
| 4 | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD |
| 5 | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD |

## 6. Change & Conflict Rule

Exact component identity is governed by `BOM.md`. Any part swap (`J2/U1/L1`, feedback/compensation values, `CP`, or LED polarity) requires written owner approval and synchronized updates to `BOM.md`, this table, and `tools/generate_hand_assembly_drawings.py`.
