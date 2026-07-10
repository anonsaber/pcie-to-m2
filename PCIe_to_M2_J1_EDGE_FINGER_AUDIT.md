# J1 PCIe Edge Finger Audit

This document tracks the PCIe edge geometry before it becomes production-locked.

## Current Status

- `J1` now uses the project-local production-candidate footprint `Production:PCIe_x8_mech_x4_active_edge_candidate` on the PCB.
- It is electrically mapped as active PCIe x4 only.
- The physical edge is treated as x8-length mechanical geometry with active x4 copper only.
- The x8 dummy span remains mechanical only and must not gain copper, mask opening, or gold-finger plating.
- Edge fingers are fabricated PCB copper/features, not BOM parts.
- The J1 lower edge is now based on KiCad's bundled `Connector_PCBEdge:BUS_PCIexpress_x8` outline geometry for the full x8 mechanical length, using the board transform recorded below.
- The project-specific middle relief cutout is retained so the longer mechanical edge can clear a closed x4 slot end while still preserving x8 slot compatibility intent.
- The first manufacturing/orientation check is documented in `PCIe_to_M2_J1_MANUFACTURING_CHECK.md`.
- Current conclusion: A/B orientation is a preliminary pass by KiCad convention, while JLCPCB/JLC order acceptance remains conditional pending Gerber/JLCDFM or support confirmation.

## Current PCB Geometry Snapshot

From `PCIe_to_M2.kicad_pcb`:

| Item | Current Value |
| --- | --- |
| Pad count | 64 pads, A1-A32 and B1-B32 |
| Pad center X range | `48.65 mm` to `81.65 mm` |
| Pad center span | `33.00 mm` |
| Pad copper X bbox | `48.30 mm` to `82.00 mm` |
| Normal pad center Y | `34.55 mm` |
| Short pad center Y | `34.00 mm` for `A1` and `B31` |
| Normal pad size | `0.70 mm x 4.30 mm` |
| Short pad size | `0.70 mm x 3.20 mm` for `A1` and `B31` |
| Pad layer convention | KiCad standard: `A` pads on `B.Cu`, `B` pads on `F.Cu` |

## Reference Geometry

KiCad's bundled `Connector_PCBEdge:BUS_PCIexpress_x8` is the current mechanical geometry reference for the whole insertable edge. KiCad's bundled `Connector_PCBEdge:BUS_PCIexpress_x4` remains useful for checking the active x4 pad span and the x4-slot relief position.

Observed reference values from the KiCad library footprint:

| Item | KiCad Reference |
| --- | --- |
| Active pad count on this PCB | 64 pads, A1-A32 and B1-B32 |
| Active x4 pad center span | `33.00 mm` reference |
| x8 mechanical edge reference span | x8 `BUS_PCIexpress_x8` outline, copied with the transform below |
| Normal pad size | `0.70 mm x 4.30 mm` |
| Short insertion-detect pads | `A1` and `B31` use `0.70 mm x 3.20 mm` in the library reference |
| Key gap | Between pad 11 and pad 12 |

The bundled KiCad footprints include `Edge.Cuts` outline and key geometry. The user has approved using standard KiCad/JLC `Connector_PCBEdge` geometry as the final acceptable source. The x8 mechanical edge in `PCIe_to_M2.kicad_pcb` is therefore aligned to KiCad `BUS_PCIexpress_x8` with this transform:

```text
KiCad board X = footprint X + 48.65 mm
KiCad board Y = footprint Y + 34.55 mm
```

This maps the footprint insertion-edge bottom to board `Y = 38.00 mm`, the left edge to about `X = 48.00 mm`, and the x8 right edge to about `X = 99.30 mm`. The right-side dummy span follows the x8 mechanical template but has no copper. The only project-specific modification is the middle x4-slot relief cutout between the active x4 span and dummy mechanical span.

## Allowed Adjustment Window

The user has explicitly allowed local J1-region adjustment:

- J1 x8 mechanical edge span, active x4 edge-finger span, horizontal position, and nearby PCIe key/notch/relief board-frame details may be adjusted left/right by about `2-3 mm`.
- The adjustment is for PCIe contact alignment, cleaner finger geometry, or manufacturability.
- The board maximum height must not change.
- The edge-finger vertical position and insertion-edge height must not change.
- The overall visual board shape/profile must remain recognizable and locked to the current intent.
- Any J1 board-frame change must be mirrored into `SPEC-PCIE-to-M.2.dxf` when safe.

## Production-Candidate Footprint

The candidate footprint was added at:

- `Production.pretty/PCIe_x8_mech_x4_active_edge_candidate.kicad_mod`

Current production-candidate decisions:

- Pads are copied from KiCad `Connector_PCBEdge:BUS_PCIexpress_x4`.
- The full lower board edge remains aligned to KiCad `Connector_PCBEdge:BUS_PCIexpress_x8` mechanically.
- The dummy x8 span has no pads and no exposed copper.
- The footprint is marked `exclude_from_pos_files` and `exclude_from_bom`.
- DRC passes after placement.

## Manufacturing Check Snapshot

The current J1 manufacturing check is conditionally positive:

- A/B orientation follows KiCad's `Connector_PCBEdge:BUS_PCIexpress_x4` convention: `A` pads on `B.Cu`, `B` pads on `F.Cu`.
- Active x4 copper is present only on A1-A32/B1-B32.
- The x8 dummy span is mechanical only and copper-free.
- Normal active pads leave about `1.30 mm` from the copper end to the insertion edge; short pads leave about `2.40 mm`.
- JLCPCB documents gold fingers and bevel/chamfer support, but its gold-finger help says chamfers are not available on boards smaller than `5 cm x 5 cm`.
- Because this board is about `110 mm x 38 mm`, final JLCPCB/JLC acceptance is not locked until JLCDFM/support or panelization confirms the chamfer can be made.
- This chamfer/bevel item is an ordering/manufacturing risk, not a blocker for schematic, component-value, or routing work.

See `PCIe_to_M2_J1_MANUFACTURING_CHECK.md` for the detailed checklist and fabrication-note draft.

## Next Validation Pass

Recommended next J1 pass:

1. Export Gerbers and inspect front/back orientation in an independent Gerber viewer.
2. Upload to JLCDFM or ask JLC support to confirm the x8-mechanical / x4-active edge geometry and middle x4-slot relief.
3. Confirm the gold-finger plating notes apply only to the active x4 copper span, while the dummy span remains soldermask-covered and copper-free.
4. Resolve the `110 mm x 38 mm` board-size/chamfer question with JLCPCB/JLC, possibly by panelization.
5. Synchronize `SPEC-PCIE-to-M.2.dxf` once the detailed DXF entity mapping is verified, or keep the exact blocked sync note in `PCIe_to_M2_DXF_SYNC_POLICY.md`.
6. Export fresh discussion images after any further geometry pass.

## Open Checks Before Production

- Confirm PCIe CEM pad numbering and side orientation against the final board orientation in Gerbers.
- Confirm gold-finger finish, hard-gold/ENIG decision, and bevel notes with the selected PCB vendor.
- Confirm JLCPCB can apply gold fingers/bevel to the active x4 span on this board size.
- Confirm the x8 dummy span has no copper and no exposed mask opening.
