# PCIe x4 to M.2 M-Key — Layout & Routing Rules

## 1. Stackup

- 4 layers, 1.6 mm finished thickness.
- Continuous GND reference layer directly under high-speed routing whenever practical.
- Target PCIe differential impedance: 85 Ω differential.
- Exact trace width, gap, dielectric height, copper weight, and solder-mask assumptions must be calculated from the selected PCB vendor stackup before final routing. Do not use generic PCIe width/gap values without a vendor stackup check.

### Layer Assignments

| Layer | Purpose |
|---|---|
| `F.Cu` | Component side — PCIe pair breakout, M.2 breakout, buck regulator, LEDs. |
| Inner GND | Solid reference plane with minimal splits. |
| Inner power | +3.3 V distribution and local GND areas as allowed by the final stackup. |
| `B.Cu` | Secondary routing only where it improves escape/routing; maintain reference continuity when changing layers. |

## 2. Routing Rules

### PCIe Differential Pairs

- Follow `DESIGN.md` Section 5 (Pin Map) for lane numbers and P/N polarity.
- Keep each differential pair together from connector breakout to connector breakout.
- Avoid unnecessary vias. If a pair changes layers, both members of the pair change layers together.
- Add nearby GND stitching vias around layer transitions and connector breakouts.
- Keep pair spacing consistent except where fanout geometry forces short local changes.
- Keep REFCLK away from the buck regulator switching node and from noisy power loops.
- Match P/N length within each pair during final routing. Do not over-focus on lane-to-lane matching before the physical route exists.

### Coupling and Series Components

- Do not add PCIe data AC-coupling capacitors on this adapter unless the final schematic review proves they are required for the connector-to-connector topology.
- If any series components are added later, place them in symmetric pairs and document the reason in `DESIGN.md`.
- Do not add AC coupling on REFCLK.

### Power Routing

- Keep the +12 V input loop, buck IC, input capacitors, diode/boot parts if used, inductor, and output capacitors compact.
- Keep the `SW` copper area small and away from PCIe pairs and REFCLK.
- Stitch the buck PowerPAD to GND with thermal vias in the final footprint.
- Route +3.3 V to the M.2 power pins with enough copper width/area for the 3 A first-prototype budget.
- Place M.2 local decoupling close to the socket power pins.

## 3. Copper & Exclusion Zones

- The PCIe lower edge follows a standard KiCad/JLC `Connector_PCBEdge` mechanical template, currently x8-length mechanically with active x4 copper only.
- Only the active PCIe x4 contact span may expose edge fingers.
- The x8 dummy span must remain mechanical-only with no exposed copper or mask openings.
- The middle relief cutout between active x4 and dummy span is a mechanical compatibility feature, not a copper or signal area.
- The x8 mechanical edge and active x4 edge-finger span may be shifted or resized horizontally by about 2–3 mm if needed for standard PCIe contact alignment or cleaner layout.
- Edge-finger optimization must be horizontal-only. Do not change the edge-finger height, vertical location, insertion-edge height, maximum board height, or overall board profile.
- Active edge fingers require a confirmed JLCPCB/JLC gold-finger process and bevel/chamfer handling in the final fabrication notes. Hard gold is preferred for repeated insertion; ENIG-only is a low-cycle prototype option only if explicitly accepted.
- M.2 SSD placement should remain front-side whenever practical; back-side placement is allowed only if routing or mechanical constraints justify it.

## 4. J1 Mechanical Rules

### DXF Sync Policy

- `SPEC-PCIE-to-M.2.dxf` is the mechanical source of intent, not a blind constraint.
- Hard constraints:
  - Maximum board height must not change.
  - Overall board shape/profile remains locked to the current intent.
  - No PCIe bracket geometry is added.
- The J1 PCIe edge region may be adjusted horizontally by about 2–3 mm. This includes the x8 mechanical edge, active x4 finger span, PCIe key, middle x4-slot relief cutout, and nearby board-frame details when needed for contact alignment or manufacturability.
- Adjustment must be horizontal-only; no vertical insertion-edge or board-height change is allowed.
- The DXF is an ASCII AutoCAD 2010 DXF and is editable as text.
- Initial coordinate transform: KiCad X = DXF X − 98.5, KiCad Y = DXF Y − 104.0.
- No automatic DXF geometry edit may be made until the DXF-to-KiCad entity mapping is verified by overlay or re-import.

### Workflow for J1 Board-Frame Changes

- If a future pass changes only J1 copper pads or mask openings: no DXF update required. Record the change in project notes.
- If a future pass changes `Edge.Cuts` or any board-frame geometry near J1:
  1. Make KiCad and DXF changes in the same implementation pass when mapping is verified.
  2. Keep the adjustment horizontal and within about 2–3 mm.
  3. Preserve maximum board height.
  4. Preserve the overall board profile.
  5. Re-import or overlay the DXF against KiCad `Edge.Cuts`.
  6. Run DRC.
  7. Update this document with the exact changed coordinates and delta.
- If the DXF cannot be safely edited in that pass: do not claim synchronization. Record the exact KiCad-side change, reason sync was blocked, and required future DXF action. Treat fabrication output as blocked until the mismatch is resolved or explicitly accepted.

### Current Sync Status

- J1 x8 mechanical `Edge.Cuts` aligned to KiCad `Connector_PCBEdge:BUS_PCIexpress_x8` geometry in `PCIe_to_M2.kicad_pcb`, with active x4 copper only.
- Transform used for the copied x8 mechanical reference: footprint X + 48.65 mm, footprint Y + 34.55 mm.
- Board maximum height: 38.00 mm. The copied footprint bottom edge maps to the existing insertion edge.
- Right-side x8 dummy span follows the x8 mechanical template and remains copper-free.
- Middle relief cutout between active x4 and dummy mechanical span is retained as a project-specific x4-slot compatibility feature.
- J1 active x4 pads use standard `Connector_PCBEdge:BUS_PCIexpress_x4`; this pad-only change does not require additional DXF geometry edits.
- `SPEC-PCIE-to-M.2.dxf` has not been geometry-synchronized in this pass (detailed J1 DXF entities were not safely mapped one-for-one to KiCad Edge.Cuts yet).
- Fabrication output remains blocked until either the DXF is synchronized by verified overlay/re-import or the KiCad/DXF mismatch is explicitly accepted.
- DRC was rerun after the KiCad geometry change.

## 5. DRC Policy

DRC (Design Rule Check) in KiCad verifies: copper-to-copper clearance, solder-mask bridges, copper-to-board-edge clearance, shorts between nets, text and silkscreen manufacturability, footprint/library consistency, and unconnected pads and nets.

### Review-Stage (Current)

The current stage is a reviewable placement/mechanical PCB drawing, not a fully routed production PCB.

**Enabled checks:**
- Shorts
- Copper clearance
- Solder-mask bridge
- Copper-to-board-edge clearance
- Board outline validity
- Text/silkscreen manufacturing checks
- Hole and pad geometry checks

**Intentionally ignored:**
- `unconnected_items` — board is intentionally not fully routed; unconnected pads are expected.
- `lib_footprint_mismatch` — current footprints are review placeholders, not final vendor-verified footprints.

### Production-Stage (Before Fabrication)

- Re-enable `unconnected_items`.
- Re-enable or resolve `lib_footprint_mismatch`.
- Replace review placeholders with final verified footprints.
- Route all nets.
- Run DRC and reach 0 errors / 0 warnings, except any explicitly documented fabrication-approved edge-finger rule exceptions.

## 6. Manufacturing Notes

- Active edge fingers require a confirmed JLCPCB/JLC gold-finger process.
- Hard gold finish is preferred for repeated insertion cycles.
- ENIG-only finish is acceptable as a low-cycle prototype option only if explicitly accepted.
- Edge-finger bevel/chamfer is required; confirm capability with the PCB vendor before fabrication.
- Before fabrication: confirm vendor stackup, 85 Ω differential geometry, gold-finger/bevel capability, and all DRC exclusions.
- Before ordering: generate and review Gerbers, drill files, impedance/fab notes, BOM, and assembly data.
- Component placement, M.2 placement side, and power/LED placement may be optimized inside the locked outline.
