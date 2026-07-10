# PCIe x4 to M.2 M-Key Review Status

## Current Stage

The project contains a requirements-driven KiCad review PCB. It is not a production-ready routed board yet.

Current files:

- `PCIe_to_M2_REQUIREMENTS.md`: requirements authority.
- `PCIe_to_M2_PINMAP.md`: electrical pin-map authority.
- `PCIe_to_M2_LAYOUT_RULES.md`: layout/routing rule authority.
- `PCIe_to_M2_ROUTING_SUGGESTIONS.md`: non-mandatory real-routing suggestions and reference-layout observations.
- `PCIe_to_M2_JLCPCB_PRODUCTION_PLAN.md`: JLCPCB-oriented production checklist and component lock table.
- `PCIe_to_M2_JLCDFM_UPLOAD_CHECKLIST.md`: preview-package checklist and questions for JLCDFM/JLC support.
- `PCIe_to_M2_DRC_POLICY.md`: DRC policy for review-stage vs production-stage checks.
- `PCIe_to_M2_COMPONENTS.md`: current component direction.
- `PCIe_to_M2_M2_FOOTPRINT_AUDIT.md`: TE `1-2199230-5` / LCSC `C590854` M.2 socket footprint audit.
- `PCIe_to_M2_BUCK_DECISION.md`: RT8296AHZSP / 3A first-prototype buck decision.
- `PCIe_to_M2_RT8296A_FIRST_PASS.md`: RT8296A first-pass component values, ripple, peak-current, and thermal check.
- `PCIe_to_M2_BOM_CANDIDATES.md`: first-pass RT8296A BOM candidates and layout consequences.
- `bom/PCIe_to_M2_first_pass_bom_candidates.csv`: machine-readable first-pass BOM candidate table.
- `PCIe_to_M2_JLC_SOURCING_AUDIT.md`: JLC-first sourcing policy, exceptions, and JLC-native alternates.
- `PCIe_to_M2_JLC_LIBRARY_DATA_AUDIT.md`: local JLC/EasyEDA library data downloaded for socket and buck candidates.
- `PCIe_to_M2_JLC_M2_SOCKET_ALTERNATE_SCREEN.md`: first screen of JLC-native M.2 socket alternates against the current J2 candidate.
- `PCIe_to_M2_JLC_M2_SOCKET_OVERLAY_AUDIT.md`: geometry comparison that promotes `C601195` and pauses `C19188865`.
- `PCIe_to_M2_J2_C601195_BOM_CPL_PIN1_CHECK.md`: focused J2 check for local BOM/CPL rows, `C601195` identity, pin-1/front-side orientation, and remaining JLCPCB preview boundary.
- `PCIe_to_M2_JLC_BUCK_ALTERNATE_SCREEN.md`: first screen of JLC-native buck regulator alternates against RT8296A.
- `bom/PCIe_to_M2_jlc_sourcing_audit.csv`: machine-readable JLC-first sourcing audit.
- `PCIe_to_M2_POWER_BUDGET.md`: +3.3 V rail sizing and MT7916 power-budget interpretation.
- `PCIe_to_M2_REFERENCES.md`: external connector, buck, MT7916, and manufacturing reference matrix.
- `PCIe_to_M2_SCHEMATIC_PLAN.md`: symbol-level schematic implementation plan.
- `PCIe_to_M2_J1_EDGE_FINGER_AUDIT.md`: J1 PCIe x8-mechanical / x4-active edge geometry audit and allowed adjustment window.
- `PCIe_to_M2_J1_MANUFACTURING_CHECK.md`: J1 A/B orientation and JLCPCB/JLC gold-finger manufacturing check.
- `PCIe_to_M2_DXF_SYNC_POLICY.md`: DXF/KiCad synchronization policy for outline changes.
- `PCIe_to_M2.kicad_pro`: KiCad project.
- `PCIe_to_M2.kicad_sch`: placeholder schematic note sheet.
- `PCIe_to_M2.kicad_pcb`: review PCB drawing.
- `fp-lib-table`: project-local footprint library table for review placeholders and production candidates.
- `Custom.pretty/`: project-local review footprint snapshots.
- `Production.pretty/`: project-local production-candidate footprint snapshots.
- `Production.pretty/PCIe_x8_mech_x4_active_edge_candidate.kicad_mod`: J1 x8-mechanical / x4-active PCIe edge candidate footprint.
- `Production.pretty/L_CKST0603_7p4x6p6_candidate.kicad_mod`: first-pass 7.4 mm x 6.6 mm-class buck inductor candidate footprint.
- `Production.pretty/C_1206_candidate.kicad_mod`: first-pass 1206 MLCC candidate footprint.
- `Production.pretty/C_0805_candidate.kicad_mod`: first-pass 0805 MLCC candidate footprint.
- `datasheets/easyeda/C19188865.raweasy.json` and `.bettereasy.json`: downloaded JLC/EasyEDA data for SOFNG `PCIE-67P42H`.
- `datasheets/easyeda/C601195.raweasy.json` and `.bettereasy.json`: downloaded JLC/EasyEDA data for UMAX `91302-42-067RDM`.
- `datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf`: downloaded UMAX/JLC drawing confirming the `91302-42` 4.2 mm / 67-contact / M-key connector family.
- `audit/datasheet_png/C601195/page-1.png` through `page-5.png`: rendered pages of the C601195 drawing for visual audit.
- `Production.pretty/UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195.kicad_mod`: generated JLC-native M.2 socket overlay candidate.
- `audit/footprint_svg/UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195.svg`: generated SVG preview for the `C601195` overlay candidate.
- `datasheets/easyeda/C211632.raweasy.json`, `C248609.raweasy.json`, `C207641.raweasy.json`, and `C6306034.raweasy.json` with matching `.bettereasy.json` files: downloaded JLC/EasyEDA data for buck alternates.
- `review/PCIe_to_M2_front.svg`: front-side visual review export.
- `review/PCIe_to_M2_back.svg`: back-side visual review export.
- `review/PCIe_to_M2_front_discussion.svg`: high-contrast, centered, user-facing front-side discussion export.
- `review/png/PCIe_to_M2_front_discussion.png`: raster discussion image for chat/review.
- `review/PCIe_to_M2_back_discussion.svg`: mirrored back-side discussion export for checking J1 A-side pads.
- `review/png/PCIe_to_M2_back_discussion.png`: raster back-side discussion image.
- `review/PCIe_to_M2_front_annotated.svg`: annotation-heavy internal review export.
- `fabrication/jlcdfm_preview_2026-07-09/`: non-orderable Gerber/drill preview package for J1 manufacturability review.
- `PCIe_to_M2.drc.rpt`: current KiCad DRC output.
- `PCIe_to_M2.erc.rpt`: current KiCad ERC output.

## Implemented In The PCB Drawing

- Base board outline follows the latest `SPEC-PCIE-to-M.2.dxf` intent; overall 110 mm x 38 mm envelope is preserved.
- The newest J1 x8-mechanical / x4-active `Edge.Cuts` update is present in KiCad and awaits verified DXF synchronization or explicit acceptance of the KiCad-side local geometry.
- Lower-left and lower-middle contour now follows the updated DXF detail, including the increased lower-left usable area and the more detailed edge-finger bevel/notch segments.
- DXF-derived maximum board height and overall silhouette are treated as locked mechanical constraints.
- J1-region local horizontal adjustment is allowed within about 2-3 mm for PCIe contact alignment or manufacturability, but it must not change maximum height, insertion-edge height, or the overall board profile.
- No PCIe bracket geometry.
- `J1`: PCIe x8-length mechanical board edge with active x4 gold fingers, used as the host-side connector into the standard PCIe slot.
- `J2`: M.2 M-key socket, currently using the UMAX `91302-42-067RDM` / JLCPCB `C601195` production-candidate footprint for placement review.
- JLC-first sourcing audit now flags `C590854` as a geometry reference with stock risk and promotes `C601195` as the first JLC-native M.2 socket substitution candidate. `C601195` has matching M-key missing-pad geometry and a downloaded drawing confirming `91302-42`, 4.2 mm height, 67 contacts, and key-ID option `M`. `C19188865` is paused because its downloaded missing-pad pattern does not match the current M-key footprint.
- Design intent remains PCIe Gen3 x4 from edge connector to M.2 socket, regardless of whether a specific installed module uses fewer lanes.
- Primary module target remains M-key 2280 NVMe; the user-confirmed M-key MT7916 module is tracked as a compatibility target pending exact card pinout and load testing.
- Active PCIe x4 edge-finger area; any further optimization may shift/resize the x8 mechanical edge and active x4 copper horizontally by about 2-3 mm only, with no vertical height change.
- J1 x8 mechanical `Edge.Cuts` is now aligned to the KiCad `Connector_PCBEdge:BUS_PCIexpress_x8` outline/key/right-end geometry using the documented board transform.
- J1 remains electrically x4 only. The right-side x4-length dummy span is mechanical and copper-free.
- A middle relief cutout is retained between active x4 and dummy span for x4-slot physical compatibility.
- J1 now uses `Production:PCIe_x8_mech_x4_active_edge_candidate`, with active x4 pads copied from KiCad `Connector_PCBEdge:BUS_PCIexpress_x4`.
- The J1 candidate follows KiCad's A/B layer convention: A pads on `B.Cu`, B pads on `F.Cu`; this is a preliminary orientation pass, with final confirmation still required in Gerber/JLCDFM review.
- M.2 M-key 2280 connector and module keep-clear shifted right to match the updated DXF; current review layout shows front-side placement, but requirements allow back-side placement if routing or mechanical constraints justify it.
- M.2 2280 grounded standoff shifted right to the updated DXF position.
- RT8296AHZSP 12V to 3.3V 3A buck regulator placement area.
- First-pass RT8296A candidate BOM now exists: `U1` RT8296AHZSP, `L1` preferred `C3002639` 10 uH inductor, `CIN1/CIN2` preferred `C5449000`, `COUT1/COUT2` preferred `C129302`, `CBOOT/CSS` candidate `C14663`, and `CCOMP` candidate `C1613`.
- JLC-first sourcing audit now keeps RT8296A as the electrical baseline but marks it as a sourcing exception unless JLC global sourcing/consignment/hand assembly is accepted. JLC-native buck alternates `C211632`, `C248609`, `C207641`, and `C6306034` now have local EasyEDA data for comparison.
- First buck alternate screen currently ranks `AX3484ESA / C211632` as the first practical JLC-native regulator to evaluate, followed by `FR8209SPCTR / C248609`.
- `L1`, `CIN1/CIN2`, and `COUT1/COUT2` now use larger candidate footprint sizing in the PCB drawing instead of tiny review placeholders; this gives a more realistic buck area for visual discussion while still requiring supplier drawing verification.
- Power-budget documentation now treats the intended M.2 MT7916 direction as about 9 W maximum, 3 A recommended, and 2.5 A minimum, while keeping the board rail target at 3 A.
- U1 review footprint pin nets aligned to RT8296A pin functions: BOOT, VIN, SW, GND, FB, COMP, EN, SS, and exposed-pad GND.
- Buck power island moved further left into the updated lower-left available area, increasing visual/mechanical clearance from the M.2 connector while staying inside the DXF outline.
- Buck power island and ACT LED group raised slightly to increase clearance from the lower-left board edge.
- Buck inductor and output capacitor placeholders moved upward into the available upper-left blank area while preserving a compact buck island.
- Buck input-side placeholders pulled inward from the left board edge; output-side placeholders were tucked left/down so the buck island does not move closer to the M.2 connector.
- ACT LED group shifted slightly right on its own, without moving the buck power island.
- Buck input capacitors, inductor, output capacitors, and feedback placeholders have been tightened into a more compact reference-inspired power island while keeping DRC clean.
- RT8296 required small passives are now represented: bootstrap capacitor, soft-start capacitor, enable pull-up, and compensation RC.
- No large visible bulk capacitor placeholder is used in the current review layout.
- Power LED removed from the lean review layout.
- `ACT LED`: module activity indicator driven from the M.2 DAS/DSS# signal.
- Activity LED kept in the left low-speed area, with resistor and LED grouped as a compact pair.
- Small review components moved inside the DXF-derived board outline.
- M.2 local decoupling reduced from six small placeholders to four, rearranged as a compact 2x2 group, shifted slightly down/right for clearer separation from the M.2 connector, and kept out of the visible 2280 SSD body keep-clear area.
- Diagonal routing-intent lines removed from the PCB drawing; real traces are intentionally absent until controlled-impedance routing begins.
- Default preview exports exclude `Cmts.User` and `F.Fab` annotation layers so review notes do not clutter the user-facing image.
- Added a high-contrast centered discussion export so the true board outline, labels, connector positions, LEDs, buck area, and M.2 standoff are easier to inspect in chat; non-PCB outside reference frames are hidden.
- Replaced the previous `J2` review placeholder with the TE `1-2199230-5` / LCSC `C590854` production-candidate footprint in the PCB drawing.
- Rotated the candidate footprint into the board's vertical M.2 connector orientation, preserved the original x4/sideband/power net mapping, grounded the mechanical shield tabs, and kept DRC clean.
- Added a production-candidate TE `1-2199230-5` / LCSC `C590854` M.2 socket footprint in `Production.pretty`, with a clean footprint-only discussion preview under `audit/footprint_svg/`.
- Replaced PCB `J2` with `Production:UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195`, preserving the previous placement and known net assignments.
- Corrected the C601195 fine-pitch contact pad orientation for the placed vertical connector and moved colliding silkscreen corner marks off `F.SilkS`; DRC is clean after the substitution.
- Added a focused J2 `C601195` BOM/CPL and pin-1 check. Local BOM/CPL precheck passes, and J2 is internally consistent as a top/front-side socket at 90 degrees; the real JLCPCB server-side BOM/CPL preview remains pending.

## Not Production-Ready Yet

- The schematic is not a complete manufacturable schematic.
- A symbol-level schematic implementation plan now exists, but the KiCad schematic is still a review block diagram.
- The PCB now uses production-candidate footprints for both J1 and J2, but neither is fully production-locked until the remaining side-orientation, drawing, real connector fit, and JLCPCB/JLC checks are complete.
- J2 is not production-locked even though the PCB now uses `C601195`; local BOM/CPL and pin-1/front-side checks are documented as a preliminary pass, but JLCPCB server-side BOM/CPL acceptance and real insertion-orientation confirmation are still required. `C19188865` is paused due to key-gap mismatch, and `C590854` remains a geometry fallback.
- J1 manufacturing check is conditionally positive, but JLCPCB/JLC acceptance is still blocked by Gerber/JLCDFM review and the `110 mm x 38 mm` board-size/chamfer question.
- A non-orderable JLCDFM preview package exists for that review, but it must not be used as a final order package.
- J1 chamfer/bevel acceptance is now treated as an ordering/manufacturing risk, not a blocker for schematic, component-value, or routing work.
- J1 x8-mechanical / x4-active `Edge.Cuts` changed in KiCad in the latest pass. DXF geometry synchronization is recorded as blocked pending verified entity mapping in `PCIe_to_M2_DXF_SYNC_POLICY.md`.
- High-speed pairs are not yet routed.
- The buck regulator circuit is a placement/power-intent block, not a finalized compensated regulator design.
- RT8296A first-pass values and BOM candidates are now documented, and candidate-sized power footprints are placed, but exact supplier-verified footprints, JLC/LCSC assembly availability, inductor DCR/saturation current, capacitor DC-bias derating, compensation verification, substitutions, and thermal behavior are not finalized.
- U1 is not production-locked because RT8296A remains an electrical baseline but not yet a JLC-first sourcing solution. Several JLC-native buck candidates now have local EasyEDA data, but no regulator has passed pinout/compensation/thermal replacement review.
- MT7916 support is not production-ready until the exact M-key card pinout, module length/retention, full-load current, startup behavior, and thermal behavior are checked.
- Review-stage DRC is currently clean with `unconnected_items` and `lib_footprint_mismatch` intentionally ignored per `PCIe_to_M2_DRC_POLICY.md`.
- Production-stage DRC is not complete until final footprints are selected and all nets are routed.
- Current ERC report has 0 errors and 0 warnings.

## Next Implementation Pass

1. Use `PCIe_to_M2_JLCPCB_PRODUCTION_PLAN.md` to drive production-readiness decisions.
2. Use `PCIe_to_M2_J2_C601195_BOM_CPL_PIN1_CHECK.md` to upload the J2 BOM/CPL preview to JLCPCB, then confirm `C601195` auto-match, top/front side, rotation, and insertion direction.
3. Build a complete symbol-level schematic from `PCIe_to_M2_SCHEMATIC_PLAN.md`.
4. Use `PCIe_to_M2_J1_MANUFACTURING_CHECK.md` to run the J1 Gerber/JLCDFM manufacturing check, including final A/B orientation and board-size/chamfer acceptance.
5. Verify the J1 DXF entity mapping and synchronize `SPEC-PCIE-to-M.2.dxf`, or get explicit acceptance that KiCad is the fabrication geometry authority for this local J1 change.
6. Compare JLC-native buck alternates against RT8296A, starting with `AX3484ESA / C211632`; only then replace the buck review footprint and placeholder passives with verified selected footprints.
7. Use `PCIe_to_M2_ROUTING_SUGGESTIONS.md` as non-binding guidance while planning real routing.
8. Route power first: +12V input, buck input/output, +3.3V distribution, GND stitching.
9. Route sideband and LED circuits.
10. Route PCIe Gen3 x4 differential pairs with controlled-impedance geometry.
11. Re-run DRC and resolve all non-edge-finger/non-reviewed issues.
12. Export updated high-contrast, centered discussion images for mechanical and routing review.
