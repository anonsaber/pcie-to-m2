# PCIe_to_M2 JLCDFM Preview Package

This directory is a manufacturing-feasibility preview package only.

Do not use it as a final production order package.

## Contents

- `gerbers/`: KiCad Gerber export for copper, mask, paste, silkscreen, outline, and Gerber job file.
- `drill/`: Excellon drill file, drill map, and drill report.

## Purpose

This preview package exists to ask JLCPCB/JLC whether the current J1 edge is manufacturable:

- x8-mechanical PCIe-style lower edge.
- Active x4 copper/gold-finger span only.
- x8 dummy span remains copper-free and unplated.
- Board envelope about `110 mm x 38 mm`.
- Need confirmation on gold fingers and bevel/chamfer for this board size.

## Local Sanity Checks

Local checks from the exported Gerbers:

- Edge.Cuts envelope: about `110 mm x 38 mm`.
- Front copper: `32` active J1 connector-pad flashes in the x4 span.
- Back copper: `32` active J1 connector-pad flashes in the x4 span.
- Front dummy span: `0` connector-pad flashes.
- Back dummy span: `0` connector-pad flashes.
- Drill report: `1` plated hole and `4` NPTH holes.

## JLC Questions

Ask JLCPCB/JLC:

1. Can this `110 mm x 38 mm` board receive a gold-finger bevel/chamfer, or does the `5 cm x 5 cm` rule require panelization?
2. Can they accept the x8-mechanical / x4-active split where only the x4 active span has gold-finger copper?
3. If the mechanical bevel is applied along more of the J1 insertion edge, can the dummy span remain copper-free and unplated?
4. Which finish/order option should be selected for repeated insertion: hard gold/gold-finger process versus ENIG-only prototype finish?
5. Do they need an extra fabrication drawing or order note to define the active x4 gold-finger area and dummy no-copper area?

## Still Blocking Final Order

- J1 JLCDFM/support acceptance is not confirmed.
- KiCad/DXF J1 outline synchronization is still blocked unless explicitly accepted.
- J2 M.2 connector footprint is not TE/JLC/BOM locked.
- The complete production schematic does not exist yet.
- PCIe Gen3 x4 controlled-impedance routing does not exist yet.
- AX3484ESA power stage values and exact JLC/LCSC part numbers are not finalized.
