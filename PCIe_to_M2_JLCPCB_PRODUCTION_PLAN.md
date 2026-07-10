# PCIe x4 to M.2 M-Key JLCPCB Production Plan

This document tracks the path from the current review PCB toward a JLCPCB/JLC production order.

It is not a final fabrication package. It is a lock-list and decision checklist for the next engineering pass.

## 1. Current Production Readiness

Current estimate for a working JLCPCB-orderable board: about 33%.

What is already useful:

- The DXF-derived board outline is in KiCad.
- The main mechanical objects are visible: PCIe x8-mechanical / x4-active edge, M.2 socket, 2280 standoff, buck area, activity LED, M.2 decoupling.
- The design direction remains full PCIe Gen3 x4 even if a specific M-key module, including the user-confirmed MT7916 module, uses fewer lanes.
- The +3.3 V power budget has been clarified: keep a 3 A first-prototype rail, with the intended M.2 MT7916 direction treated as about 9 W max, 3 A recommended, and 2.5 A minimum reference.
- Review-stage KiCad DRC/ERC currently passes.
- Requirements, pin map, layout rules, component direction, and routing suggestions are documented.
- A symbol-level schematic implementation plan is documented.
- J1 edge-finger geometry, A/B orientation, manufacturing check, and DXF synchronization policy are now documented.
- RT8296A first-pass BOM candidates now exist for the buck IC, inductor, input capacitors, output capacitors, bootstrap, soft-start, and compensation capacitor.
- The PCB now uses larger first-pass candidate footprints for `L1`, `CIN1/CIN2`, and `COUT1/COUT2`, and the buck area remains DRC-clean with those sizes.
- A JLC-first sourcing audit now exists, including JLC-native M.2 socket alternates and JLC-native buck regulator alternates.
- Local JLC/EasyEDA data has now been downloaded for the main J2 socket alternates and several JLC-native buck alternates.
- A JLC M.2 socket overlay audit now supports `C601195` as the placed JLC-native J2 candidate; its downloaded drawing supports the 4.2 mm / 67-contact / M-key identity. `C19188865` is paused because its downloaded key-gap pattern does not match the current M-key footprint.
- A focused J2 BOM/CPL and pin-1 check now records that the local J2 BOM/CPL rows are internally consistent and use `C601195`; the JLCPCB web preview upload is still pending.
- A JLC-native buck screen now ranks `AX3484ESA / C211632` as the first practical regulator to evaluate against RT8296A because both page data and local EasyEDA footprint data are available.
- A non-orderable JLCDFM preview Gerber/drill package has been generated at `fabrication/jlcdfm_preview_2026-07-09/`.

What prevents ordering:

- The schematic is not yet a complete production schematic.
- J1 and J2 have production-candidate footprints, but neither is fully production-locked. J1 still needs Gerber/JLCDFM acceptance; J2 now uses the `C601195` candidate and has passed local BOM/CPL plus pin-1/front-side precheck, but still needs JLCPCB server-side BOM/CPL preview and real insertion-orientation confirmation.
- J1 local horizontal adjustment is allowed, but any J1 board-frame change must be synchronized with the DXF or recorded as blocked.
- No PCIe Gen3 x4 controlled-impedance routing exists yet.
- The buck regulator circuit is not fully footprint-verified, routed, thermally checked, or load-tested.
- The RT8296A power budget and first-pass BOM candidates are documented, but exact footprints, BOM/CPL upload results, compensation verification, thermal copper, and substitutions are not locked.
- The current `J2` JLC-native socket candidate must pass JLC BOM/CPL mapping and real insertion-orientation checks before BOM lock.
- The current `U1` RT8296A direction has an assembly-source risk; JLC-native buck alternates must be evaluated before a strict JLCPCB-assembled order.
- JLCPCB stackup, impedance geometry, final gold-finger/bevel notes, BOM, CPL, Gerbers, drill files, and assembly rules are not ready.
- JLCPCB's `5 cm x 5 cm` chamfer note may block a single-board `110 mm x 38 mm` gold-finger chamfer unless JLCDFM/support or panelization clears it. This is an ordering/manufacturing risk, not a schematic or routing blocker.

## 2. Recommended JLCPCB Order Strategy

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

## 3. JLCPCB Manufacturing Assumptions To Verify

| Item | Current Direction | Status |
| --- | --- | --- |
| Layer count | 4 layers | Direction set, stackup not locked |
| Thickness | 1.6 mm | Direction set, tolerance must be accepted |
| Surface finish | Gold-finger / hard-gold process preferred; ENIG-only only for explicitly accepted low-cycle prototype | Needs final JLC order option confirmation |
| Gold fingers | Active x4 span only | Local geometry ready; needs Gerber/JLCDFM confirmation |
| Bevel/chamfer | Required for the J1 insertion edge, with active x4 as the critical contact span | Pad-edge clearance is OK locally; board-size acceptance still open |
| Controlled impedance | 85 ohm differential for PCIe pairs | Needs JLCPCB impedance calculator / stackup |
| Copper weight | likely 1 oz outer, standard inner | Not locked |
| Solder mask | Any readable color; black is acceptable if inspection remains clear | Not locked |
| Panelization | Avoid V-cut through gold-finger area | Needs order review |

JLCPCB notes to keep in mind:

- JLCPCB lists controlled impedance support for 4-layer and higher boards with a stated impedance tolerance of +/-10%.
- JLCPCB's gold-finger help says that with ENIG selected the fingers will have gold, while HASL covers the fingers with tin.
- JLCPCB's gold-finger help says chamfers are not available on boards smaller than 5 cm x 5 cm. Our board is about 110 mm x 38 mm, so this must be checked with support because one dimension is below 50 mm even though the long dimension is above it.
- For a 1.6 mm board, JLCPCB's gold-finger help indicates the bevel design must leave enough copper-free distance from the board edge so the bevel does not cut the fingers or expose unwanted copper.
- Current J1 geometry leaves about `1.30 mm` from normal active pad copper to the insertion edge, and about `2.40 mm` from shortened pad copper to the insertion edge.
- The x8 dummy span must remain copper-free and should not be included in the gold-finger plating area. If a mechanical bevel extends into the dummy span, it must not expose copper or create plated dummy contacts.

## 4. Component Lock Table

| Function | Candidate | JLC/LCSC Status | Lock Status | Next Action |
| --- | --- | --- | --- | --- |
| M.2 M-key socket | Placed JLC candidate UMAX `91302-42-067RDM` / `C601195`; geometry fallback TE `1-2199230-5` / `C590854`; paused lead `C19188865` | `C601195` has JLC page, local EasyEDA data, and downloaded drawing support; `C590854` has stock risk; `C19188865` has JLC data but mismatched key-gap geometry | `C601195` footprint placed as `J2` and DRC-clean after pad-orientation/silkscreen cleanup; local BOM/CPL and pin-1/front-side precheck passes; `C19188865` paused due to key-gap mismatch | Upload the J2 preview BOM/CPL to JLCPCB and confirm auto-match, top/front side, rotation, and insertion direction before BOM lock. |
| PCIe edge fingers | KiCad `Connector_PCBEdge:BUS_PCIexpress_x8` for x8 mechanical edge; `BUS_PCIexpress_x4` for active x4 copper span | Fabricated as PCB edge, not a placed component | Production-candidate footprint placed; local A/B orientation check passes by KiCad convention; JLC acceptance remains conditional | Export Gerbers, inspect front/back, run JLCDFM/support check for x8-mechanical / x4-active gold fingers, resolve board-size/chamfer question, and confirm dummy-span copper exclusion. |
| Buck regulator | Electrical baseline Richtek `RT8296AHZSP`; first practical JLC alternate `AX3484ESA / C211632`; second `FR8209SPCTR / C248609`; MP2307-family lead `C6306034` | RT8296A source is open; several JLC alternates now have both JLC pages and local EasyEDA data | RT8296A preferred electrically; sourcing exception unless JLC global sourcing/consignment is accepted | Compare AX3484 pinout, footprint, compensation, and thermal behavior against RT8296A first. |
| Buck inductor | Preferred `C3002639` / CENKER `CKST0603-10uH/M`; alternates `C2041441`, `C9185` | Candidate parts identified | Candidate-sized footprint placed, not supplier-verified/BOM locked | Verify pad geometry, height, saturation current, DCR, thermal behavior, cost, and JLC assembly class. |
| Buck input capacitors | `C5449000` / `10 uF 50 V X7R 1206 x2` | Candidate part identified | Candidate-sized footprints placed, not supplier-verified/BOM locked | Verify DC-bias derating, ripple behavior, footprint, stock, and assembly class. |
| Buck output capacitors | `C129302` / `22 uF 16 V X5R 0805 x2` | Candidate part identified | Candidate-sized footprints placed, not supplier-verified/BOM locked | Verify DC-bias derating and whether 0805 effective capacitance is enough; consider 1206/1210 or extra capacitance if testing requires it. |
| Buck compensation/feedback/soft-start | `75 kOhm`, `24 kOhm`, `13 kOhm`, `3.3 nF`, `0.1 uF` first-pass | Capacitor candidates exist for `C14663` and `C1613`; resistors TBD during BOM upload | Values set, exact resistor C-numbers open | Use `PCIe_to_M2_RT8296A_FIRST_PASS.md`; recheck stability after exact L/C parts are chosen. |
| Buck bootstrap/enable | `0.1 uF` CBOOT and `100 kOhm` EN pull-up | `C14663` candidate for CBOOT/CSS; resistor TBD | Candidate parts, not BOM locked | Select exact JLC/LCSC resistor part and confirm capacitor availability. |
| M.2 local decoupling | Four local capacitors near M.2 socket | Count direction set, values not selected | Open | Likely mix of bulk-ish ceramic and HF bypass after power rail review. |
| Activity LED | 0603/0805 green LED + resistor | Not selected | Open | Pick LED current and JLC part numbers. |
| M.2 standoff | M2 screw/standoff, grounded pad | Mechanical part, not SMT | Open | Confirm actual screw/standoff hardware and keepout. |

## 5. Immediate Next Work

The next concrete engineering pass should be:

1. Use `PCIe_to_M2_J2_C601195_BOM_CPL_PIN1_CHECK.md` and `bom/jlc_preview_j2/` to verify the placed `C601195` J2 footprint in JLCPCB BOM/CPL preview, then confirm pin-1/front-side insertion against an actual connector or assembly preview.
2. Use `PCIe_to_M2_J1_MANUFACTURING_CHECK.md` to drive the J1 Gerber/JLCDFM check for A/B orientation, x8-mechanical / x4-active gold fingers, and board-size/chamfer acceptance.
3. Continue the schematic and power pass because chamfer acceptance does not affect routing topology.
4. Upload or send the non-orderable preview package under `fabrication/jlcdfm_preview_2026-07-09/` for J1 manufacturability feedback when convenient.
5. Verify and synchronize `SPEC-PCIE-to-M.2.dxf` for the J1 x8-mechanical / x4-active Edge.Cuts change, or get explicit acceptance that KiCad is the local fabrication geometry authority for this mismatch.
6. Create the complete production schematic.
7. Convert the schematic from block diagram to symbol-level schematic using `PCIe_to_M2_PINMAP.md` and `PCIe_to_M2_POWER_BUDGET.md`.
8. Use `PCIe_to_M2_JLC_SOURCING_AUDIT.md`, `PCIe_to_M2_JLC_LIBRARY_DATA_AUDIT.md`, and `PCIe_to_M2_JLC_M2_SOCKET_ALTERNATE_SCREEN.md` to resolve the remaining J2 BOM/CPL risk and U1 buck sourcing risk before locking footprints.
9. Use `PCIe_to_M2_BOM_CANDIDATES.md` to turn the selected JLC-first candidates into verified footprints and BOM/CPL entries.
10. Confirm exact M-key MT7916 card pinout and mechanical retention if that module is part of the first prototype test.
11. Generate a first BOM candidate and run a JLCPCB/JLCDFM/BOM upload check.

## 6. Decisions Needed From User

These decisions block final production direction:

- Do we want JLCPCB to assemble parts, or order PCB only and hand-solder the first prototype?
- If using JLCPCB assembly, are extended-library parts acceptable?
- Is a higher first-prototype cost acceptable if it reduces hand-soldering risk?
- Should the first prototype prioritize "most likely to work electrically" over "cheapest possible order"?

## 7. Sources Checked

- JLCPCB PCB capabilities: https://jlcpcb.com/capabilities/pcb-capabilities
- JLCPCB PCBA capabilities: https://jlcpcb.com/capabilities/pcb-assembly-capabilities
- JLCPCB gold fingers help: https://jlcpcb.com/help/article/jlcpcb-gold-fingers
- JLCPCB hard gold overview: https://jlcpcb.com/blog/hard-gold-pcb-finish
- LCSC `C590854` / TE `1-2199230-5`: https://www.lcsc.com/product-detail/C590854.html
- TE `1-2199230-5`: https://www.te.com/en/product-1-2199230-5.html
- JLCPCB `C601195` / UMAX `91302-42-067RDM`: https://jlcpcb.com/partdetail/UMAX-91302_42067RDM/C601195
- Local UMAX/JLC drawing: `datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf`
- Richtek RT8296A datasheet: https://www.richtek.com/assets/product_file/RT8296A/DS8296A-07.pdf
- Richtek RT8296AHZSP evaluation board: https://www.richtek.com/m/Design%20Support/Reference%20Design/UG8296AHZSP?sc_lang=en
- Project reference matrix: `PCIe_to_M2_REFERENCES.md`
- Power budget interpretation: `PCIe_to_M2_POWER_BUDGET.md`
- RT8296A first-pass power design: `PCIe_to_M2_RT8296A_FIRST_PASS.md`
- RT8296A first-pass BOM candidates: `PCIe_to_M2_BOM_CANDIDATES.md`
- JLC-first sourcing audit: `PCIe_to_M2_JLC_SOURCING_AUDIT.md`
- JLC/EasyEDA library data audit: `PCIe_to_M2_JLC_LIBRARY_DATA_AUDIT.md`
- JLC M.2 socket alternate screen: `PCIe_to_M2_JLC_M2_SOCKET_ALTERNATE_SCREEN.md`
- JLC M.2 socket overlay audit: `PCIe_to_M2_JLC_M2_SOCKET_OVERLAY_AUDIT.md`
- JLC-native buck alternate screen: `PCIe_to_M2_JLC_BUCK_ALTERNATE_SCREEN.md`
- Symbol-level schematic plan: `PCIe_to_M2_SCHEMATIC_PLAN.md`
- J1 edge-finger audit: `PCIe_to_M2_J1_EDGE_FINGER_AUDIT.md`
- J1 manufacturing check: `PCIe_to_M2_J1_MANUFACTURING_CHECK.md`
- JLCDFM upload checklist: `PCIe_to_M2_JLCDFM_UPLOAD_CHECKLIST.md`
- DXF synchronization policy: `PCIe_to_M2_DXF_SYNC_POLICY.md`
