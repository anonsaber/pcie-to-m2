# JLCDFM Preview Upload Checklist

This checklist is for the generated preview package:

- `fabrication/jlcdfm_preview_2026-07-09/`

This is not a production release package. It is for JLCDFM / JLC support review of J1 manufacturing feasibility.

## 1. Preview Package Contents

Generated files:

- Gerbers: `fabrication/jlcdfm_preview_2026-07-09/gerbers/`
- Drill files and report: `fabrication/jlcdfm_preview_2026-07-09/drill/`

Generated local sanity checks:

- Edge.Cuts envelope reads as about `110 mm x 38 mm`.
- Front copper Gerber has `32` J1 active connector pads in the active x4 span.
- Back copper Gerber has `32` J1 active connector pads in the active x4 span.
- The x8 dummy span check found `0` connector-pad flashes in the dummy span on front copper.
- The x8 dummy span check found `0` connector-pad flashes in the dummy span on back copper.
- Drill report contains `1` plated hole and `4` NPTH holes.

## 2. Must-Ask JLC Questions

Ask JLCPCB/JLC these questions before treating this as orderable:

1. Can this `110 mm x 38 mm` board receive a gold-finger bevel/chamfer, or does the `5 cm x 5 cm` chamfer rule require panelization?
2. Can they accept an x8-mechanical PCIe edge where only the active x4 span has gold-finger copper and the remaining x4-length dummy span has no copper?
3. If their bevel process is applied along the whole J1 insertion edge, can the dummy span stay soldermask-covered and copper-free?
4. What order option should be selected for repeated insertion: hard gold / gold-finger process versus ENIG-only prototype finish?
5. Can they keep tooling tabs, mouse bites, and V-cut features away from the J1 gold-finger/contact edge?
6. Do they need a separate fabrication drawing or order note to define the active x4 gold-finger area and dummy no-copper area?

## 3. Draft Upload Note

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

## 4. Do Not Order Yet

Do not use this preview package as a production order until:

- J1 manufacturing acceptance is confirmed.
- The KiCad/DXF J1 outline delta is synchronized or explicitly accepted.
- The M.2 connector footprint is checked against the TE drawing and real connector orientation.
- The complete schematic exists and ERC/DRC policy is upgraded from review-stage to production-stage.
- PCIe Gen3 x4 controlled-impedance routing exists.
- AX3484ESA parts, compensation, inductor, capacitors, and thermal copper are finalized.
- BOM/CPL and assembly-side choices are ready.
