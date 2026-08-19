# PCIe x4 to M.2 M-Key — Production Plan

## 1. Production Readiness

Current estimate for a first-prototype JLCPCB order package: about 92%.

What is already useful:

- The DXF-derived board outline is in KiCad.
- The main mechanical objects are visible: PCIe x8-mechanical / x4-active edge, M.2 socket, 2280 standoff, buck area, activity LED, M.2 decoupling.
- The design direction remains full PCIe Gen3 x4 even if a specific M-key module, including the user-confirmed MT7916 module, uses fewer lanes.
- The +3.3 V power budget has been clarified: keep a 3 A first-prototype rail, with the intended M.2 MT7916 direction treated as about 9 W max, 3 A recommended, and 2.5 A minimum reference.
- The connected schematic reports 0 ERC errors and 0 warnings. All nine PCIe/REFCLK differential pairs, both inner GND planes, return vias, buck local routing, main power distribution, M.2/J1 grounds, activity LED, PEDET, slot 3.3 V contacts, `PERST#`, `PEWAKE#`, and `PRSNT#` are now in the formal PCB; DRC reports 0 violations and 0 unconnected items.
- Requirements, pin map, layout rules, component direction, and routing suggestions are documented.
- The schematic now carries explicit J1/J2/RT8296A/M.2 capacitor/PEDET/activity LED nets, with unused/reserved pins deliberately marked no-connect.
- J1 edge-finger geometry, A/B orientation, manufacturing check, and DXF synchronization policy are now documented.
- RT8296AHZSP BOM candidates now exist for the buck IC, inductor, input capacitors, output capacitors, bootstrap, soft-start, and compensation capacitor.
- The PCB now uses larger first-pass candidate footprints for `L1`, `CIN1/CIN2`, and `COUT1/COUT2`, and the buck area remains DRC-clean with those sizes.
- A JLC-first sourcing audit now exists, supporting the selected JLC-native M.2 socket and buck regulator.
- Local JLC/EasyEDA data has now been downloaded for the main J2 socket candidate and the selected JLC-native buck regulator.
- A JLC M.2 socket overlay audit now supports `C601195` as the placed JLC-native J2 candidate; its downloaded drawing supports the 4.2 mm / 67-contact / M-key identity.
- A focused J2 BOM/CPL and pin-1 check records that the local rows are internally consistent and use `C601195`; the live JLCPCB preview accepts J2 on the top side at 90 degrees. The preview pin-1 marker agrees with the UMAX drawing and the socket opens toward the 2280 standoff.
- A current full-board local BOM/CPL preview set exists under `bom/jlc_preview_current/`. It is regenerated from the formal PCB by `tools/generate_jlc_bom_cpl.py`; all 21 assembly references and C-numbers agree with the schematic, J2 is Top/90 degrees/`C601195`, and retained H3 is excluded as mechanical hardware. The live JLC Standard-PCBA preview accepts all 14 consolidated BOM lines and all 21 placements.
- Live JLC Standard-PCBA preview found `AX3484ESA / C211632` out of stock and confirmed `RT8296AHZSP / C259730` in stock; the latter is now selected.
- Live JLC preview also accepted `C282519` for all four 100 nF/50 V/0603 capacitors and `C76637` for all four 22 uF/16 V/0805 capacitors after duplicate BOM rows were consolidated.
- JLC placement review exposed and allowed correction of the activity LED polarity: `DACT1` is now 180 degrees in the CPL, with pin 1/cathode on `DAS_DSS#` and pin 2/anode on the resistor-fed `ACT_LED_A` net.
- The order flow reaches the final quote page without a BOM or placement blocker. The observed five-board PCB+assembly quote was USD 179.21 on 2026-08-18; nothing was saved to cart or ordered.
- A current non-orderable JLCDFM/JLCPCB preview Gerber/drill package has been regenerated at `fabrication/jlcdfm_preview_2026-08-18/` from the formal DRC-clean PCB.

What prevents ordering:

- The schematic is connected and ERC-clean after the RT8296A and live-stock BOM changes.
- J1 and J2 have production-candidate footprints. J1 still needs explicit gold-finger/chamfer manufacturing acceptance; J2 uses `C601195` and has passed local plus live JLC BOM/CPL, package, side, rotation, pin-1, and insertion-direction checks.
- J1 local horizontal adjustment is allowed, but any J1 board-frame change must be synchronized with the DXF or recorded as blocked.
- PCIe Gen3 x4 and REFCLK routing is geometry-clean, the automated adjacent-plane continuity audit passes with zero findings, and the locked-copper pair-length report is stored under `audit/`. Fabrication impedance review remains.
- The buck regulator circuit is routed and DRC-clean, but exact power-part land patterns, thermal behavior, compensation, and load performance are not yet production-verified.
- The RT8296A power budget and Richtek-reference values are documented, but final BOM/CPL placement review, thermal behavior, and prototype stability are not locked.
- The current `J2` JLC-native socket candidate has passed the live JLC BOM/CPL and visual insertion-orientation checks; physical first-article fit remains a prototype test.
- The current `U1` direction uses RT8296AHZSP / C259730, a JLCPCB-native part with live assembly stock observed.
- JLCPCB `JLC04161H-1080` is the selected impedance stackup candidate; final gold-finger/bevel acceptance, BOM, CPL, Gerbers, drill files, and assembly rules are not ready.
- JLCPCB's `5 cm x 5 cm` chamfer note may block a single-board `110 mm x 38 mm` gold-finger chamfer unless JLCDFM/support or panelization clears it. This is an ordering/manufacturing risk, not a schematic or routing blocker.
- J1 manufacturing acceptance is not confirmed.
- KiCad and DXF currently match bidirectionally for all 28 lines and 5 arcs at `110 x 38 mm`; this check must be repeated after any outline change.
- The M.2 connector footprint has been checked against the downloaded UMAX/JLC drawing; JLC server-side assembly rotation and real connector/card insertion orientation remain to be confirmed.
- PCIe Gen3 x4 controlled-impedance and low-speed/power/GND routing are complete and DRC-clean; automated adjacent-reference-plane verification passes.
- RT8296A thermal behavior, inductor/capacitor derating, and prototype stability are not finalized.
- Local BOM/CPL and assembly-side data have passed the JLCPCB server-side preview. Re-run the preview after any placement, rotation, or BOM change.

## 2. JLCPCB Order Strategy

Recommended first prototype path:

- Continue schematic, power, and routing work while J1 chamfer acceptance remains open.
- Use JLCPCB PCB fabrication with 4 layers, 1.6 mm FR-4, controlled impedance, and explicit gold-finger/bevel notes for J1 when the order package is ready.
- Prefer a proper gold-finger / hard-gold edge finish for repeated insertion. ENIG-only should be treated as a low-cycle prototype choice unless JLC explicitly accepts it for this use.
- Prefer JLCPCB Standard PCBA only after the BOM upload confirms that the M.2 socket, buck IC, inductor, and passives can be assembled.
- If the M.2 socket or buck power parts cannot be assembled reliably by JLCPCB, order PCB only and hand-solder / hot-air the difficult parts for the first prototype.

Reasoning:

- This board needs gold fingers and likely controlled impedance; those are manufacturing-sensitive options.
- JLCPCB's public PCBA capability table shows gold fingers / castellated holes / edge plating are not supported in one assembly class and supported in another, so the final PCBA class must be checked before ordering.
- The M.2 connector is a fine-pitch mechanical connector; it should be assembled only with a verified footprint and confirmed part availability.

## 3. Manufacturing Assumptions

| Item | Current Direction | Status |
| --- | --- | --- |
| Layer count | 4 layers | Locked for current route |
| Thickness | 1.6 mm order option; about 1.52 mm published finished stackup | JLC `JLC04161H-1080` candidate selected; tolerance must be accepted |
| Surface finish | Gold-finger / hard-gold process preferred; ENIG-only only for explicitly accepted low-cycle prototype | Needs final JLC order option confirmation |
| Gold fingers | Active x4 span only | Local geometry ready; needs Gerber/JLCDFM confirmation |
| Bevel/chamfer | Required for the J1 insertion edge, with active x4 as the critical contact span | Pad-edge clearance is OK locally; board-size acceptance still open |
| Controlled impedance | 85 ohm differential; 0.123 mm width / 0.1524 mm gap on outer layers | Calculated with JLCPCB calculator for `JLC04161H-1080`; must match order selection |
| Copper weight | 1 oz outer, 0.5 oz inner | Locked to selected impedance candidate |
| Solder mask | Any readable color; black is acceptable if inspection remains clear | Not locked |
| Panelization | Avoid V-cut through gold-finger area | Needs order review |

JLCPCB notes to keep in mind:

- JLCPCB lists controlled impedance support for 4-layer and higher boards with a stated impedance tolerance of +/-10%.
- For `JLC04161H-1080`, JLCPCB's calculator gives 4.86 mil trace width at 6 mil gap for an 85-ohm non-coplanar differential pair on L1/L4 against L2/L3. The board uses the rounded metric values 0.123 mm / 0.1524 mm.
- JLCPCB lists 0.10/0.10 mm as a supported 1 oz trace/space capability and 0.09/0.09 mm for multilayer boards; only short connector fanouts use 0.100 mm on this design.
- JLCPCB's gold-finger help says that with ENIG selected the fingers will have gold, while HASL covers the fingers with tin.
- JLCPCB's gold-finger help says chamfers are not available on boards smaller than 5 cm x 5 cm. Our board is about 110 mm x 38 mm, so this must be checked with support because one dimension is below 50 mm even though the long dimension is above it.
- For a 1.6 mm board, JLCPCB's gold-finger help indicates the bevel design must leave enough copper-free distance from the board edge so the bevel does not cut the fingers or expose unwanted copper.
- Current J1 geometry leaves about `1.30 mm` from normal active pad copper to the insertion edge, and about `2.40 mm` from shortened pad copper to the insertion edge.
- The x8 dummy span must remain copper-free and should not be included in the gold-finger plating area. If a mechanical bevel extends into the dummy span, it must not expose copper or create plated dummy contacts.

## 4. Component Lock Table

| Function | Candidate | JLC/LCSC Status | Lock Status | Next Action |
| --- | --- | --- | --- | --- |
| M.2 M-key socket | Placed JLC candidate UMAX `91302-42-067RDM` / `C601195` | `C601195` has JLC page, local EasyEDA data, and downloaded drawing support | `C601195` footprint placed as `J2` and DRC-clean after pad-orientation/silkscreen cleanup; local BOM/CPL and pin-1/front-side precheck passes | Upload the J2 preview BOM/CPL to JLCPCB and confirm auto-match, top/front side, rotation, and insertion direction before BOM lock. |
| PCIe edge fingers | KiCad `Connector_PCBEdge:BUS_PCIexpress_x8` for x8 mechanical edge; `BUS_PCIexpress_x4` for active x4 copper span | Fabricated as PCB edge, not a placed component | Production-candidate footprint placed; local A/B orientation check passes by KiCad convention; JLC acceptance remains conditional | Export Gerbers, inspect front/back, run JLCDFM/support check for x8-mechanical / x4-active gold fingers, resolve board-size/chamfer question, and confirm dummy-span copper exclusion. |
| Buck regulator | Selected `RT8296AHZSP / C259730` | Live JLC preview showed 6277 stock | Pin-compatible with routed SOP-8-EP footprint; Richtek 3.3 V values applied | Re-run BOM/CPL placement review and prototype thermal/load testing. |
| Buck inductor | Preferred `C3002639` / CENKER `CKST0603-10uH/M` | Candidate parts identified | Candidate-sized footprint placed, not supplier-verified/BOM locked | Verify pad geometry, height, saturation current, DCR, thermal behavior, cost, and JLC assembly class. |
| Buck input capacitors | `C5449000` / `10 uF 50 V X7R 1206 x2` | Candidate part identified | Candidate-sized footprints placed, not supplier-verified/BOM locked | Verify DC-bias derating, ripple behavior, footprint, stock, and assembly class. |
| Buck output capacitors | `C76637` / `22 uF 16 V X5R 0805 x2` | Live JLC preview accepted | Package/BOM locked for prototype | Verify DC-bias derating and output transient behavior on the first prototype. |
| Buck compensation/feedback/soft-start | `75 kOhm`, `24 kOhm`, `13 kOhm`, `3.3 nF`, `0.1 uF` | `C23242`, `C23352`, `C22797`, `C1613`, `C282519` accepted in live preview | Values follow the Richtek 3.3 V/3 A application circuit | Recheck output voltage and stability on the first prototype. |
| Buck bootstrap/enable | `100 nF` CBOOT1 and `100 kOhm` EN pull-up | `C282519` and `C25803` accepted in live preview | Values follow the RT8296A reference circuit | Confirm startup behavior on the first prototype. |
| M.2 local decoupling | `C_M2_1/2`: `C76637` 22 uF; `C_M2_3/4`: `C282519` 100 nF | Live JLC package and BOM match accepted | Locked for prototype | Validate rail transient behavior on the first prototype. |
| Activity LED | `DACT1 C84267` + `RACT1 C4190` | Live JLC preview accepted | Polarity corrected; CPL rotation is 180 degrees | Confirm brightness and DAS/DSS# behavior on the first prototype. |
| M.2 standoff | M2 screw/standoff, grounded pad | Mechanical part, not SMT | Open | Confirm actual screw/standoff hardware and keepout. |

## 5. Pre-Order Checklist

### 5.1 Preview Package Contents

A non-orderable JLCDFM/JLCPCB preview package is at `fabrication/jlcdfm_preview_2026-08-18/`:

- Upload-ready flat Gerber/drill ZIP: `fabrication/jlcdfm_preview_2026-08-18/PCIe_to_M2_GERBER_DRILL_PREVIEW_2026-08-18.zip`
- Impedance requirement workbook: `fabrication/jlcdfm_preview_2026-08-18/PCIe_to_M2_JLC_impedance_requirement.xlsx`
- BOM/CPL upload files: `bom/jlc_preview_current/`

Local sanity checks:

- Edge.Cuts envelope reads as about `110 mm x 38 mm`.
- Front copper Gerber has `32` J1 active connector pads in the active x4 span.
- Back copper Gerber has `32` J1 active connector pads in the active x4 span.
- The x8 dummy span check found `0` connector-pad flashes in the dummy span on front copper.
- The x8 dummy span check found `0` connector-pad flashes in the dummy span on back copper.
- The regenerated drill file contains the routed plated vias plus the two J2 locating holes; removed H1/H2 mounting holes are absent. H3 is a plated M.2 standoff pad in the copper/board data.
- Current formal `Edge.Cuts` and `SPEC-PCIE-to-M.2.dxf` pass bidirectional geometry matching: `28` lines, `5` arcs, closed outline, `110.000 x 38.000 mm` bounds. Re-run `tools/verify_outline_sync.py` after any mechanical edit.

### 5.2 Must-Ask JLC Questions

Ask JLCPCB/JLC these questions before treating this as orderable:

1. Can this `110 mm x 38 mm` board receive a gold-finger bevel/chamfer, or does the `5 cm x 5 cm` chamfer rule require panelization?
2. Can they accept an x8-mechanical PCIe edge where only the active x4 span has gold-finger copper and the remaining x4-length dummy span has no copper?
3. If their bevel process is applied along the whole J1 insertion edge, can the dummy span stay soldermask-covered and copper-free?
4. What order option should be selected for repeated insertion: hard gold / gold-finger process versus ENIG-only prototype finish?
5. Can they keep tooling tabs, mouse bites, and V-cut features away from the J1 gold-finger/contact edge?
6. Do they need a separate fabrication drawing or order note to define the active x4 gold-finger area and dummy no-copper area?

### 5.3 Draft Upload Note for JLC Support

Use wording like this when asking for support review:

```text
This is a JLCDFM/manufacturing-feasibility preview, not a final order release.

J1 is a PCIe board edge:
- Mechanical length follows PCIe x8-style edge geometry.
- Only the active x4 span has copper/gold-finger contacts.
- The remaining x4-length dummy span must stay copper-free, soldermask-covered, and must not be plated as gold fingers.
- Board outline is about 110 mm x 38 mm.
- Please confirm whether gold fingers and bevel/chamfer are manufacturable on this board size, or whether panelization is required because of the 5 cm x 5 cm chamfer rule.
- If the bevel is applied along the full J1 insertion edge, that is acceptable only if the dummy span remains copper-free and unplated.
```

### 5.4 Pre-Order Gates

Do not order until:

- J1 manufacturing acceptance is confirmed.
- The KiCad/DXF J1 outline delta is synchronized or explicitly accepted.
- The M.2 connector footprint is checked against the TE drawing and real connector orientation.
- The complete schematic exists and ERC/DRC policy is upgraded from review-stage to production-stage.
- PCIe Gen3 x4 controlled-impedance routing exists.
- RT8296AHZSP parts, compensation, inductor, capacitors, and thermal copper are finalized.
- BOM/CPL and assembly-side choices are ready.

## 6. Remaining Decisions

These decisions block final production direction:

- Do we want JLCPCB to assemble parts, or order PCB only and hand-solder the first prototype?
- If using JLCPCB assembly, are extended-library parts acceptable?
- Is a higher first-prototype cost acceptable if it reduces hand-soldering risk?
- Should the first prototype prioritize "most likely to work electrically" over "cheapest possible order"?

Next engineering steps:

1. Obtain explicit JLC manufacturing acceptance for the x8-mechanical / x4-active gold fingers and the board-size/chamfer limitation.
2. Upload or send the candidate package under `fabrication/jlcdfm_preview_2026-08-18/` for that J1 manufacturability feedback.
3. Keep `SPEC-PCIE-to-M.2.dxf` synchronized after any J1/Edge.Cuts change; the current PCB/DXF bidirectional check passes.
4. Re-run BOM/CPL stock and placement review immediately before ordering; the current live preview is accepted.
5. Build a small first article and verify J2 fit, 3.3 V startup/ripple/temperature, LED behavior, PCIe link width/speed, and sustained module load.
9. Confirm exact M-key MT7916 card pinout and mechanical retention if that module is part of the first prototype test.
10. After the remaining footprint decisions are locked, regenerate Gerbers/drill/BOM/CPL and run the JLCPCB/JLCDFM upload checks.

### Key References

- JLCPCB PCB capabilities: https://jlcpcb.com/capabilities/pcb-capabilities
- JLCPCB controlled-impedance stackups/calculator: https://jlcpcb.com/impedance
- JLCPCB PCBA capabilities: https://jlcpcb.com/capabilities/pcb-assembly-capabilities
- JLCPCB gold fingers help: https://jlcpcb.com/help/article/jlcpcb-gold-fingers
- JLCPCB hard gold overview: https://jlcpcb.com/blog/hard-gold-pcb-finish
- TE `1-2199230-5`: https://www.te.com/en/product-1-2199230-5.html
- JLCPCB `C601195` / UMAX `91302-42-067RDM`: https://jlcpcb.com/partdetail/UMAX-91302_42067RDM/C601195
- Local UMAX/JLC drawing: `datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf`
- RT8296AHZSP JLCPCB page: https://jlcpcb.com/partdetail/RichtekTech-RT8296AHZSP/C259730
- RT8296A datasheet: `datasheets/richtek/RT8296A_DS8296A-07.pdf`
