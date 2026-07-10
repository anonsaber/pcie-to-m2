# DXF Synchronization Policy

This document records how `SPEC-PCIE-to-M.2.dxf` and `PCIe_to_M2.kicad_pcb` must stay synchronized.

## Mechanical Authority

The DXF remains the mechanical source of intent, but it is not a blind "never touch any coordinate" constraint.

Hard constraints:

- The maximum board height must not change.
- The overall board shape/profile must remain visually and mechanically locked to the current intent.
- No PCIe bracket geometry is added.

Allowed local adjustment:

- The J1 PCIe edge region may be adjusted horizontally by about `2-3 mm`.
- This includes the x8 mechanical edge, active x4 finger span, PCIe key, middle x4-slot relief cutout, and nearby board-frame details when needed for contact alignment or manufacturability.
- The adjustment must be horizontal-only; no vertical insertion-edge or board-height change is allowed.

## Current DXF Editability

`SPEC-PCIE-to-M.2.dxf` is an ASCII AutoCAD 2010 DXF and is editable as text.

Initial coordinate inspection shows the simple board outline maps approximately as:

```text
KiCad X = DXF X - 98.5
KiCad Y = DXF Y - 104.0
```

However, the current DXF stores several nearby J1-detail entities inside block/annotation-style sections, and the exact outline entity mapping is not yet safely matched one-for-one to the KiCad `Edge.Cuts`. Because of that, no automatic DXF geometry edit should be made until the DXF-to-KiCad entity mapping is verified by overlay or re-import.

## Required Workflow For J1 Board-Frame Changes

If a future pass changes only J1 copper pads or mask openings:

- No DXF update is required.
- Record the J1 copper change in `PCIe_to_M2_J1_EDGE_FINGER_AUDIT.md`.

If a future pass changes `Edge.Cuts` or any board-frame geometry near J1:

1. Make the KiCad and DXF changes in the same implementation pass when the mapping is verified.
2. Keep the adjustment horizontal and within about `2-3 mm`.
3. Preserve maximum board height.
4. Preserve the overall board profile.
5. Re-import or overlay the DXF against KiCad `Edge.Cuts`.
6. Run DRC.
7. Update this document with the exact changed coordinates and delta.

If the DXF cannot be safely edited in that pass:

- Do not claim the DXF is synchronized.
- Record the exact KiCad-side change, reason DXF sync was blocked, and required future DXF action in this document.
- Treat fabrication output as blocked until the DXF/KiCad mismatch is resolved or explicitly accepted.

## Current Synchronization Status

- Current pass: J1 x8 mechanical `Edge.Cuts` aligned to KiCad `Connector_PCBEdge:BUS_PCIexpress_x8` geometry in `PCIe_to_M2.kicad_pcb`, with active x4 copper only.
- Transform used for the copied x8 mechanical reference: footprint `X + 48.65 mm`, footprint `Y + 34.55 mm`.
- The board maximum height remains `38.00 mm`; the copied footprint bottom edge maps to the existing insertion edge.
- The right-side x8 dummy span follows the x8 mechanical template and remains copper-free.
- The middle relief cutout between active x4 and dummy mechanical span is retained as a project-specific x4-slot compatibility feature.
- J1 active x4 pads were replaced with `Production:PCIe_x8_mech_x4_active_edge_candidate`; this pad-only change does not require additional DXF geometry edits.
- `SPEC-PCIE-to-M.2.dxf` has not been geometry-synchronized in this pass. Reason: detailed J1 DXF entities were not safely mapped one-for-one to the KiCad Edge.Cuts yet.
- Fabrication output remains blocked until either the DXF is synchronized by verified overlay/re-import or the KiCad/DXF mismatch is explicitly accepted.
- DRC was rerun after the KiCad geometry change.
