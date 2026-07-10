# PCIe x4 to M.2 M-Key Layout Rules

This document records routing and layout rules for the next PCB pass. It does not replace the final PCB vendor stackup, impedance report, or fabrication notes.

## 1. Scope

- Electrical target is PCIe Gen3 x4 only.
- The host side is a standard PCIe slot.
- The device side is one M-key PCIe endpoint module. The primary target remains M-key 2280 NVMe, with the user-confirmed M-key MT7916 module tracked as a compatibility target.
- The adapter board is passive for PCIe high-speed data, REFCLK, reset, and sideband routing.
- Do not add redrivers, retimers, switches, or bifurcation logic in this stage.

## 2. Stackup And Impedance

- Initial board target: 4 layers, 1.6 mm finished thickness.
- Use a continuous GND reference layer directly under high-speed routing whenever practical.
- Target PCIe differential impedance: 85 ohm differential.
- Exact trace width, gap, dielectric height, copper weight, and solder-mask assumptions must be calculated from the selected PCB vendor stackup before final routing.
- Do not copy generic PCIe width/gap values into the final design without a vendor stackup check.

## 3. Layer Intent

- `F.Cu`: component side, PCIe pair breakout, M.2 breakout, buck regulator, LEDs.
- Inner GND layer: solid reference plane with minimal splits.
- Inner power layer: +3.3 V distribution and local GND areas as allowed by the final stackup.
- `B.Cu`: secondary routing only where it improves escape/routing; maintain reference continuity when changing layers.

## 4. PCIe Pair Rules

- Follow `PCIe_to_M2_PINMAP.md` for lane numbers and P/N polarity.
- Keep each differential pair together from connector breakout to connector breakout.
- Avoid unnecessary vias. If a pair changes layers, both members of the pair change layers together.
- Add nearby GND stitching vias around layer transitions and connector breakouts.
- Keep pair spacing consistent except where fanout geometry forces short local changes.
- Keep REFCLK away from the buck regulator switching node and from noisy power loops.
- Match P/N length within each pair during final routing. Do not over-focus on lane-to-lane matching before the physical route exists.

## 5. Coupling And Series Components

- Do not add PCIe data AC-coupling capacitors on this adapter unless the final schematic review proves they are required for the connector-to-connector topology.
- If any series components are added later, place them in symmetric pairs and document the reason in `PCIe_to_M2_PINMAP.md`.
- Do not add AC coupling on REFCLK.

## 6. Power Layout

- Keep the +12 V input loop, buck IC, input capacitors, diode/boot parts if used, inductor, and output capacitors compact.
- Keep the `SW` copper area small and away from PCIe pairs and REFCLK.
- Stitch the buck PowerPAD to GND with thermal vias in the final footprint.
- Route +3.3 V to the M.2 power pins with enough copper width/area for the 3 A first-prototype budget.
- Place M.2 local decoupling close to the socket power pins.

## 7. Mechanical And Copper Exclusion

- Keep `Edge.Cuts` aligned to the mechanical intent of `SPEC-PCIE-to-M.2.dxf`.
- Treat the DXF-derived maximum board height as locked.
- Treat the DXF-derived overall board silhouette/profile as locked.
- Do not change board height to make component placement or routing easier.
- J1-region board-frame details may be adjusted horizontally by about `2-3 mm` when needed for PCIe contact alignment or manufacturability.
- Any J1 `Edge.Cuts` change must be synchronized back to `SPEC-PCIE-to-M.2.dxf` when safe. If not safe, record the mismatch and pending action in `PCIe_to_M2_DXF_SYNC_POLICY.md`.
- Component placement, M.2 placement side, and power/LED placement may be optimized inside the locked outline.
- The PCIe lower edge must follow a standard KiCad/JLC `Connector_PCBEdge` mechanical template, currently x8-length mechanically with active x4 copper only.
- Only the active PCIe x4 contact span may expose edge fingers.
- The x8 mechanical edge and active x4 edge-finger span may be shifted or resized horizontally by about 2-3 mm if needed for standard PCIe contact alignment or cleaner layout.
- Edge-finger optimization must be horizontal-only. Do not change the edge-finger height, vertical location, insertion-edge height, maximum board height, or overall board profile.
- The x8 dummy span must remain mechanical-only with no exposed copper or mask openings.
- The middle relief cutout between active x4 and dummy span is a mechanical compatibility feature, not a copper or signal area.
- Active edge fingers require a confirmed JLCPCB/JLC gold-finger process and bevel/chamfer handling in the final fabrication notes. Hard gold is preferred for repeated insertion; ENIG-only is a low-cycle prototype option only if explicitly accepted.
- M.2 SSD placement should remain front-side whenever practical; back-side placement is allowed only if routing or mechanical constraints justify it.

## 8. Review Gates

- Before final routing: confirm final M.2 socket footprint and PCIe edge orientation.
- Before fabrication: confirm vendor stackup, 85 ohm differential geometry, gold-finger/bevel capability, and all DRC exclusions.
- Before ordering: generate and review Gerbers, drill files, impedance/fab notes, BOM, and assembly data.
