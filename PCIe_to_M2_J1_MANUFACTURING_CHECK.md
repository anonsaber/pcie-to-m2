# J1 Edge-Finger Manufacturing Check

This document records the current manufacturing check for `J1`, the PCIe board-edge connector.

This is not a final fabrication approval. It is the current engineering conclusion before Gerber/JLCDFM upload.

## 1. Scope

The check covers:

- J1 A-side / B-side orientation in KiCad.
- Whether the current geometry is based on accepted `Connector_PCBEdge` references.
- Whether JLCPCB/JLC gold-finger and bevel rules appear compatible with an x8-mechanical / x4-active edge.
- Which items still block a production order.

## 2. Current Conclusion

The current J1 design is conditionally acceptable for the next engineering pass, but it is not fully order-cleared yet.

| Check | Status | Current Result |
| --- | --- | --- |
| A/B side orientation | Preliminary pass | The candidate footprint follows KiCad `Connector_PCBEdge:BUS_PCIexpress_x4`: `A` pads are on `B.Cu`, `B` pads are on `F.Cu`. The component/front discussion image therefore shows the `B` side of J1, and the mirrored back discussion image shows the `A` side. |
| Geometry source | Pass for local PCB work | The full insertable lower edge follows KiCad `Connector_PCBEdge:BUS_PCIexpress_x8`; active copper pads follow KiCad `Connector_PCBEdge:BUS_PCIexpress_x4`. |
| Electrical scope | Pass for current intent | Only A1-A32/B1-B32 active x4 pads have copper. The right-side x4-length dummy span has no pads and no exposed copper. |
| Pad-to-edge bevel clearance | Pass by current geometry | With the insertion edge at board `Y = 38.00 mm`, normal active pads stop at `Y = 36.70 mm`, leaving `1.30 mm` to the board edge. The short pads leave `2.40 mm`. This is above JLCPCB's listed 1.6 mm-board bevel/copper-cutting value. |
| JLCPCB gold-finger process | Conditional pass | JLCPCB documents gold fingers and chamfers/bevels, and the current design can define the active x4 area as the only gold-finger plated area. Final acceptance still requires JLCDFM/order review. |
| x8 mechanical / x4 active split | Conditional pass | The split is mechanically plausible because the dummy span has no copper and no mask opening. It still needs a JLCDFM/Gerber review because this is not a plain stock x8 card-edge with copper on all contacts. |
| Board size for chamfer | Open blocker | JLCPCB's gold-finger help says chamfers are not available on boards smaller than `5 cm x 5 cm`. This board is about `110 mm x 38 mm`, so one dimension is below `50 mm`. This must be cleared by JLC support/DFM or solved by panelization. |

## 3. Routing Blocker Status

Chamfer/bevel acceptance is not a schematic or routing blocker.

Reasoning:

- Chamfer affects insertion wear, insertion feel, and long-term contact robustness.
- It does not change the electrical pin map, differential-pair topology, buck layout, or M.2 connector placement.
- For a careful, low-insertion-count first prototype, a non-chamfered edge may be acceptable if the user accepts the mechanical risk and the PCB vendor can still fabricate the gold fingers/edge geometry.
- The final production decision still needs JLCPCB/JLC confirmation, especially if repeated insertion is expected.

So this item remains an ordering/manufacturing risk, but it should not stop schematic, component-value, or routing work.

## 4. A/B Orientation Notes

Current project convention:

- `F.Cu` is the front/component side of the board.
- `B.Cu` is the back side of the board.
- `J2` M.2 socket and the current buck/LED review layout are on the front/component side.

Current J1 candidate:

- `A1-A32` pads are on `B.Cu` / `B.Mask`.
- `B1-B32` pads are on `F.Cu` / `F.Mask`.
- `A1` and `B31` use the shortened insertion-detect pad geometry copied from the KiCad x4 reference.

This is internally consistent with KiCad's PCIe edge-footprint convention. Before ordering, the Gerber viewer should still be used to confirm that the board side facing the expected slot side maps to the intended PCIe A/B pad names.

## 5. Current Geometry Snapshot

| Item | Current Value |
| --- | --- |
| Board envelope | About `110 mm x 38 mm` |
| Insertion edge | Board lower edge, `Y = 38.00 mm` |
| Active pad count | 64 pads: A1-A32 and B1-B32 |
| Active pad center X range | `48.65 mm` to `81.65 mm` |
| Active pad copper X bbox | `48.30 mm` to `82.00 mm` |
| Normal pad size | `0.70 mm x 4.30 mm` |
| Short pad size | `0.70 mm x 3.20 mm` for A1 and B31 |
| Normal pad edge clearance to insertion edge | `1.30 mm` |
| Short pad edge clearance to insertion edge | `2.40 mm` |
| x8 mechanical lower-edge reference | About `X = 48.00 mm` to `X = 99.30 mm` |
| Dummy span | Mechanical only, copper-free |
| Middle relief | Retained as project-specific x4-slot compatibility relief |

## 6. Bevel / Chamfer Meaning

For this project, "bevel" or "chamfer" means cutting the J1 insertion edge in the PCB thickness direction so the card edge becomes sloped instead of a sharp 90-degree corner.

It does not mean changing the top-view board outline, changing the PCIe key notch, or changing the x8-mechanical / x4-active shape.

Purpose:

- Make the board slide into the PCIe slot more smoothly.
- Reduce scraping against the PCIe slot contacts.
- Reduce wear or peeling risk at the gold-finger edge.
- Match normal card-edge connector practice for PCIe-style boards.

The critical bevel area is the J1 insertion edge at the active x4 gold fingers. If the PCB vendor applies the mechanical bevel along more of the J1 insertion edge, that can be acceptable, but the x8 dummy span must remain copper-free and must not receive exposed copper or gold-finger plating.

## 7. Manufacturing Notes Draft

These are draft notes for a later fabrication package, not final order text yet:

- 4-layer FR-4, `1.6 mm` nominal thickness.
- J1 is an x8-mechanical PCIe board edge with active x4 copper only.
- Apply gold-finger plating only to the active x4 pads on J1, both sides.
- Prefer hard gold / JLC gold-finger process for repeated insertion. ENIG-only is acceptable only if the first prototype is treated as low-cycle and JLC explicitly accepts it for the intended edge connector.
- Bevel/chamfer the J1 insertion edge as accepted by JLCPCB/JLC. The active x4 span is the critical contact area; any mechanically beveled dummy span must still stay copper-free and unplated.
- Do not add gold plating, exposed copper, or soldermask openings to the x8 dummy span.
- Do not place V-cut, mouse bites, tooling tabs, or panel breakaway features through the gold-finger contact area.
- Resolve the JLCPCB `5 cm x 5 cm` chamfer limitation before ordering. If a single `110 mm x 38 mm` board is not accepted for chamfer, use panelization or a vendor-approved fabrication note.

## 8. Remaining Approval Steps

Before the board can be called JLCPCB-orderable:

1. Export Gerbers and inspect both front and back in an independent Gerber viewer.
2. Confirm J1 front/back side orientation against the final PCIe slot-facing convention.
3. Upload Gerbers to JLCDFM or send them to JLC support and confirm that x8-mechanical / x4-active gold fingers are acceptable.
4. Confirm whether the `110 mm x 38 mm` single-board outline can receive chamfer, or choose a panelization strategy.
5. Confirm that JLC will keep the dummy x8 span copper-free and not plate it as a gold-finger region.
6. Only after these checks, write final Gerber fabrication notes.

## 9. References

- Local J1 audit: `PCIe_to_M2_J1_EDGE_FINGER_AUDIT.md`
- Local DXF sync policy: `PCIe_to_M2_DXF_SYNC_POLICY.md`
- KiCad footprint library: https://kicad.github.io/footprints/Connector_PCBEdge.html
- JLCPCB gold fingers help: https://jlcpcb.com/help/article/jlcpcb-gold-fingers
- JLCPCB hard gold overview: https://jlcpcb.com/blog/hard-gold-pcb-finish
