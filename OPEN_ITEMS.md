# Open Items

This file is the single checklist for unfinished work before a JLCPCB order.

## Current Status

- Schematic ERC: pass, `0` messages under project ERC rules.
- PCB DRC: pass, `0` geometry/clearance violations, `0` unconnected items, and `0` footprint errors under project DRC rules. All nine PCIe/REFCLK differential pairs, power, ground, buck-local, activity, PEDET, `PERST#`, `PEWAKE#`, and `PRSNT#` nets are connected.
- Current full-board BOM/CPL files were regenerated from the formal PCB under `bom/jlc_preview_current/`. `tools/generate_jlc_bom_cpl.py` cross-checks 21 assembly references against both the schematic and PCB, confirms every C-number is present, and reports PASS. The live JLCPCB Standard-PCBA preview accepts all 14 consolidated BOM lines and all 21 placements.
- Not ready to order yet.
- The optional upper-left and upper-right 3 mm board mounting holes are removed by user requirement; H3 remains as the M.2 module standoff.

## Ordering Blockers

| Area | Item | Status | Next Action |
| --- | --- | --- | --- |
| JLC BOM/CPL | Upload and review current BOM/CPL | Cleared | Live preview accepts 14 BOM lines/21 placements. Re-run after any BOM, footprint, position, or rotation change. |
| J2 M.2 socket | Confirm `C601195` production match | Cleared for prototype | Live preview accepts UMAX `91302-42-067RDM`, top side, rotation `90`; pin-1 marker and opening direction agree with the local UMAX drawing and 2280 standoff. Verify physical fit on first article. |
| J1 PCIe edge | Confirm JLCDFM/gold-finger acceptance | Pending | Run Gerber/JLCDFM or ask JLC support about x8-mechanical / x4-active gold fingers, dummy no-copper span, and chamfer on this board size. |
| J1/DXF geometry | Keep KiCad and DXF synchronized | Cleared | `SPEC-PCIE-to-M.2.dxf` was regenerated from formal `Edge.Cuts`; bidirectional entity matching, closure, and `110 x 38 mm` bounds pass via `tools/verify_outline_sync.py`. Re-run after any outline change. |
| Buck values | Verify RT8296A values in prototype | Pending | Richtek 3.3 V reference values are `RFB1=75k`, `RFB2=24k`, `RCOMP1=13k`, `CCOMP1=3.3nF`, `CBOOT1=100nF`, `CSS1=100nF`, `REN1=100k`; confirm output/stability with final layout and prototype load test. |
| Buck thermal | Check RT8296A heat margin | Pending | Confirm exposed-pad copper, thermal vias/copper area, and 3A load temperature expectation. |
| Controlled impedance | Nine-pair geometry imported; stackup candidate selected | In progress | Keep JLCPCB `JLC04161H-1080` selected at order time, then run the final pair-length, skew, and via-count report against the locked copper. |
| Inner-plane continuity | Adjacent-plane automated screen passes | Cleared | `tools/audit_reference_continuity.py` reports PASS with zero findings for all F.Cu/In1 and B.Cu/In2 PCIe reference corridors. Re-run after any copper change. |
| Final Gerbers | Current candidate package regenerated | In progress | Gerbers/drill were regenerated after the LED polarity correction. Keep as a candidate until J1 gold-finger/chamfer acceptance is resolved. |

## BOM Items Still Needing Exact JLC Parts

Exact C-numbers are assigned in the schematic and regenerated local BOM for all 21 placed assembly parts. The live JLC preview accepted stock, assembly class, package matches, and top-side placement. `DACT1` polarity was corrected and is now 180 degrees in the CPL. Re-run `python3 tools/generate_jlc_bom_cpl.py` and the live preview after any schematic, footprint, or placement change.

## Design Risks To Keep Visible

- The exact M-key MT7916 module must be checked for length, keep-clear, mounting, and whether it needs non-PCIe signals such as USB for Bluetooth or management.
- The project still intentionally excludes USB, Bluetooth sideband, SMBus management, redriver/retimer, Gen4, and Gen5.
- JLCPCB chamfer/gold-finger rules may require support approval or panelization because the board is not a normal large PCIe card.
- JLC web preview acceptance is complete for the current files; first-article mechanical fit and electrical load testing remain necessary.

## Routing Feasibility Audit (2026-08-14)

- A temporary Specctra/Freerouting run was performed outside the project files using only `F.Cu` and `B.Cu` as signal layers. Both inner layers were reserved for solid GND reference.
- The board geometry can accommodate the x4 data lanes, REFCLK, power, and local control nets without changing the locked board height. A TX/REFCLK candidate moves the complete J2/2280 mounting group 3.0 mm right; this candidate placement is not yet written into the formal PCB.
- The best ordinary autoroute still left `PERST#`, `PEWAKE#`, one `PER0_P` connection, and several GND/power joins unfinished depending on rule set.
- The ordinary autorouter does not preserve PCIe P/N coupling, pair spacing, matched pair vias, or useful skew limits. Its output was rejected and was not imported into `PCIe_to_M2.kicad_pcb`.
- Final routing must use paired interactive/manual routing for all four TX pairs, all four RX pairs, and REFCLK, followed by pair-length/skew review and DRC.
- A separate manual-routing candidate now connects all four RX pairs, `PER0_P/N` through `PER3_P/N`, from J2 to J1 with `0.145 mm` traces and `0.127 mm` long-run copper gap. The four-pair candidate adds no shorts, clearance, board-edge, crossing, hole-clearance, or differential-gap DRC violations; its unconnected count falls from `107` to `99` as expected.
- `PER2/3` remain on F.Cu after clearing J2's lower shell pad. `PER0/1` use matched F.Cu/B.Cu transitions and stay on B.Cu until immediately above their J1 fingers, avoiding crossings with the two lower RX lanes.
- Candidate copper-length audit after local 45-degree tuning: `PER0` P/N skew `0.000 mm`, `PER1` `0.093 mm`, `PER2` `0.000 mm`, and `PER3` `0.001 mm` at report precision. Final acceptance still requires the complete-board length/skew report after all nine pairs are routed.
- A separate joint TX/REFCLK candidate now connects `PET0/1/2/3_P/N` and `REFCLK_P/N` with no shorts, clearance, crossing, hole-clearance, or board-edge DRC violations. The only seven reported items are existing local footprint-library warnings.
- The TX/REFCLK candidate keeps `PET3` on B.Cu and uses symmetric, staggered F.Cu/B.Cu transitions for REFCLK and `PET0/1/2` to resolve the reversed J2-to-J1 routing order without using either GND plane as a signal layer.
- Candidate P/N copper-length skew is `0.000 mm` for REFCLK, `0.081 mm` each for `PET0/1/2`, and `0.000 mm` for `PET3` at report precision. REFCLK and `PET0/1/2` use three through-vias per conductor; `PET3` uses one.
- Clean review plots are under `audit/routing_preview_2026-08-17/tx_all/`. They intentionally show copper and board outline without the discussion annotations used in placement previews.
- The validated RX and TX/REFCLK routes are generated by `tools/route_high_speed_pairs.py` outside the formal PCB. They are deliberately not imported yet.
- The RX route has been translated locally to follow the 3.0 mm J2 shift and remains geometry-clean by itself. Its candidate report contains only the same seven footprint-library warnings.
- The first nine-pair merge was rejected: it produced `59` real routing violations plus the seven footprint-library warnings. The conflict is structural: existing `PER0/1` B.Cu trunks intersect TX B.Cu escapes, while `PER2/3` F.Cu trunks overlap the TX F.Cu reorder corridor.
- A second four-layer merge architecture now has a dedicated `RX_COMBINED` generator instead of overlaying the old independent RX route. It nests all four RX pairs on F.Cu below J2, changes to B.Cu in reverse order, and keeps the long B.Cu channels ordered by their J1 targets. RX-only and the full nine-pair candidate now add `0` real geometry DRC violations; the only seven reported items are existing local footprint-library warnings.
- Joint-candidate RX copper-length skew is `0.028 mm` for `PER0`, `0.010 mm` for `PER1`, `0.019 mm` for `PER2`, and `0.011 mm` for `PER3`. TX/REFCLK remains `0.000 mm` for REFCLK, `0.081 mm` for `PET0/1/2`, and `0.000 mm` for `PET3`.
- The RX B.Cu via-to-pair tapers use `0.100 mm` traces for a short local fanout; long coupled runs use `0.123 mm`. JLCPCB's published capability accepts 0.10/0.10 mm for 1 oz copper and 0.09/0.09 mm on multilayer boards, so this is manufacturable but intentionally confined to the short escape section.
- The same candidate moves `COUT1/COUT2` into the upper buck area at `(14.0, 3.0)` and `(18.0, 3.0)` mm. TX/REFCLK remains geometry-clean after that placement change. These are candidate coordinates only; the formal PCB is unchanged.
- A second mechanical experiment moved the complete M.2 group 12.0 mm right and extended only the right edge by 9.0 mm. It was rejected because TX/REFCLK alone then produced `23` real routing violations before RX was added; extra board length did not solve the J2 pair-order and via-corridor problem. The generator has been restored to the validated 3.0 mm shift and unextended outline.
- The clean nine-pair route has been imported into `PCIe_to_M2.kicad_pcb`. Both inner GND planes and the first eight high-speed return vias are filled and DRC-clean.
- `ACT_LED_A`, `BS`, `SS`, and `EN` are now routed. A trial route showed that `FB`, `COMP`, and `COMP_RC` cross with the current small-passive arrangement, so that trial was rejected instead of being forced into the formal board.
- The pin-compatible RT8296A feedback/compensation passives retain the routed `FB`, `COMP`, `COMP_RC`, `SW`, local +12 V/+3.3 V, and local GND topology. The M.2 3.3 V rail was moved 1.0 mm right to preserve sideband breakout room.
- M.2 ground fanout now uses a centre F.Cu ground bus with two plane vias. J1 ground contacts use local F/B ground pours tied to existing stitching vias. PCIe slot 3.3 V contacts are joined locally but remain isolated from the buck-generated M.2 3.3 V rail.
- Main PCIe 12 V, M.2 3.3 V, and DAS/DSS# activity routing are present. `RPEDET1` was moved beside J2 pin 69 and now uses two short top-layer connections.
- After removing the optional H1 mounting hole, `REN1` was moved into the released upper-left area. Its +12 V feed uses the quiet left perimeter and EN uses a bottom-layer upper-edge path; all buck-local nets are now connected without geometry violations.
- `PERST#` and `PEWAKE#` now share a narrow `In1.Cu` corridor below the F.Cu high-speed trunks, descend before the REFCLK tuning bend, then return to their native J1 sides. The automated adjacent-plane screen reports no finding for either net. A new GND stitch at `(52.5, 28.5)` reconnects the left J1 edge-pour lobe after the sideband clearances.
- `PRSNT#` now routes around the high-speed bundle: F.Cu crosses above the left board recess, a short `In1.Cu` drop at `x=27.6 mm` stays left of the long F.Cu trunks, and B.Cu uses the clear `y=18 mm` corridor before returning from the right of the J1 fanout.
- Routing completion result: formal DRC passes with `0` violations and `0` unconnected items. Next action is the final adjacent-plane continuity/return-path audit, followed by regenerated BOM/CPL and fabrication outputs.
- The automated adjacent-plane audit is stored at `audit/REFERENCE_PLANE_CONTINUITY_AUDIT_2026-08-18.md` and now passes with zero findings. DAS/DSS# and its 3.3 V LED branch use screened perimeter paths. The 12 V trunk uses a two-inner-layer, reference-clear route generated by `tools/search_12v_inner_route.py`; it is 0.8 mm wide, about 123.27 mm long, and uses three added layer transitions. At the estimated 0.92 A 12 V input current, first-order copper loss is about 0.064 W with about 0.070 V drop. Re-run DRC and the adjacent-plane audit after any copper change.
- The four-layer direction is retained. A six-layer fallback is no longer needed for the present high-speed geometry unless later power/GND completion uncovers a new, documented obstruction.

## Recently Cleared

- Completed the live JLCPCB PCB/PCBA flow through the final quote page without saving to cart: 4-layer stackup mapping, ENIG/gold fingers, controlled impedance, top-side assembly, 14 BOM lines, and 21 placements were accepted. The observed five-board quote was USD 179.21 on 2026-08-18.
- Confirmed J2 as `C601195`, top/90 degrees, with pin 1 and insertion direction consistent with the UMAX drawing and the 2280 standoff.
- Corrected `DACT1` polarity by rotating the LED 180 degrees and aligning pin 1/cathode to `DAS_DSS#`; regenerated CPL reports `DACT1` Top/180 degrees and DRC remains clean.
- Regenerated the formal full-board JLC BOM/CPL from current PCB positions. The deterministic local check reports 21/21 assembly references, no missing C-numbers, schematic/BOM agreement, and J2 at Top/90 degrees with `C601195`; only server-side JLC preview and physical insertion-direction confirmation remain.
- Replaced the legacy 12 V reference-plane crossing with a DRC-clean two-inner-layer route. The formal adjacent-plane audit now passes with zero findings.
- Replaced the deep REFCLK_P triangular length-tuning detour with four shallow, straight-sided 45-degree trapezoidal bumps. REFCLK copper length is unchanged to report precision, and DRC/reference-plane results are unchanged.
- Moved DAS/DSS# to a top/left perimeter route and moved the 3.3 V activity-LED feed out of the B.Cu PCIe reference corridor. Both are DRC-clean and absent from the adjacent-plane audit; findings fell from 46 to 24.
- Completed `PERST#`, `PEWAKE#`, and `PRSNT#`; the formal PCB now reaches `0` DRC violations and `0` unconnected items.
- Removed optional H1/H2 upper board mounting holes while retaining the grounded H3 M.2 standoff; PCB remains at `0` geometry violations.
- Synchronized `SPEC-PCIE-to-M.2.dxf` to formal KiCad `Edge.Cuts`. The DXF is now outline-only, and PCB-to-DXF plus DXF-to-PCB geometry checks pass for all 28 lines and 5 arcs.
- KiCad PCB loads; invalid experimental routing was removed. The clean routing baseline has `0` geometry violations and `107` expected unconnected items.
- KiCad schematic loads and ERC runs clean.
- Live JLC preview found AX3484ESA/C211632 out of stock; U1 changed to pin-compatible RT8296AHZSP/C259730, restoring the Richtek reference `75k/24k` divider and `13k/3.3nF` compensation network.
- Invalid top-level KiCad `design_rules` and `net_tie` blocks removed.
- BOM/CPL reference names normalized to JLC-friendly names such as `CBOOT1`, `DACT1`, `RACT1`, and `RPEDET1`.
