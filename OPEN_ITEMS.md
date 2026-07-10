# Open Items

This file is the single checklist for unfinished work before a JLCPCB order.

## Current Status

- Schematic ERC: pass, `0` messages under project ERC rules.
- PCB DRC: pass, `0` violations and `0` unconnected pads.
- Local full-board BOM/CPL cross-check: pass under `bom/jlc_preview_current/`.
- Not ready to order yet.

## Ordering Blockers

| Area | Item | Status | Next Action |
| --- | --- | --- | --- |
| JLC BOM/CPL | Upload current BOM/CPL preview to JLCPCB | Pending | Upload `bom/jlc_preview_current/PCIe_to_M2_current_jlc_bom_preview.csv` and `bom/jlc_preview_current/PCIe_to_M2_current_jlc_cpl_preview.csv`; confirm auto-match, top side, rotation, and missing C-numbers. |
| J2 M.2 socket | Confirm `C601195` production match | Pending | Verify JLC preview accepts `J2` as UMAX `91302-42-067RDM`, top side, rotation `90`, and correct pin-1/front insertion direction. |
| J1 PCIe edge | Confirm JLCDFM/gold-finger acceptance | Pending | Run Gerber/JLCDFM or ask JLC support about x8-mechanical / x4-active gold fingers, dummy no-copper span, and chamfer on this board size. |
| J1/DXF geometry | Resolve KiCad/DXF authority | Pending | Either synchronize DXF with the KiCad x8-mechanical / x4-active J1 edge change or explicitly record KiCad as fabrication authority for this mismatch. |
| Buck values | Verify AX3484 compensation and feedback | Pending | Recheck `RFB1=61.9k`, `RFB2=24k`, `RCOMP1=13k`, `CCOMP1=3.3nF`, `CSS1=100nF`, `REN1=100k` against AX3484 datasheet and final L/C parts. |
| Buck thermal | Check AX3484 heat margin | Pending | Confirm exposed-pad copper, thermal vias/copper area, and 3A load temperature expectation. |
| Controlled impedance | Real routing not complete | Pending | Route PCIe x4 and REFCLK as 85 ohm differential pairs with continuous GND reference and review pair length/skew. |
| Final Gerbers | Current package is preview only | Pending | Generate fresh production Gerbers/drill after J1/J2/BOM/routing are locked. |

## BOM Items Still Needing Exact JLC Parts

These currently have blank or TBD C-numbers in the local preview and must be selected during upload or before BOM lock:

- `RFB1`
- `RFB2`
- `RCOMP1`
- `REN1`
- `RACT1`
- `RPEDET1`
- `DACT1`
- `C_M2_1`, `C_M2_2`, `C_M2_3`, `C_M2_4`

## Design Risks To Keep Visible

- The exact M-key MT7916 module must be checked for length, keep-clear, mounting, and whether it needs non-PCIe signals such as USB for Bluetooth or management.
- The project still intentionally excludes USB, Bluetooth sideband, SMBus management, redriver/retimer, Gen4, and Gen5.
- JLCPCB chamfer/gold-finger rules may require support approval or panelization because the board is not a normal large PCIe card.
- Current review footprints are useful for layout and local checks, but production lock still requires JLC web preview acceptance.

## Recently Cleared

- KiCad PCB loads and DRC runs clean.
- KiCad schematic loads and ERC runs clean.
- AX3484 feedback divider corrected from the inherited `75k/24k` baseline to `61.9k/24k`.
- Invalid top-level KiCad `design_rules` and `net_tie` blocks removed.
- BOM/CPL reference names normalized to JLC-friendly names such as `CBOOT1`, `DACT1`, `RACT1`, and `RPEDET1`.
