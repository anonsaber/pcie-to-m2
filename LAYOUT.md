# PCIe x4 to M.2 M-Key — Layout & Routing Rules

## 1. Stackup

- 4 layers, ordered as 1.6 mm nominal thickness.
- Selected impedance candidate: JLCPCB `JLC04161H-1080`, whose published finished thickness is about 1.52 mm (±10%) for the 1.6 mm order option, with 1 oz outer copper, 0.5 oz inner copper, 0.0764 mm 1080 prepreg from L1-to-L2 and L3-to-L4, and a 1.265 mm center core.
- Continuous GND reference layer directly under high-speed routing whenever practical.
- Target PCIe differential impedance: 85 Ω differential.
- JLCPCB's impedance calculator gives `4.86 mil` (0.1234 mm) trace width with `6 mil` (0.1524 mm) copper gap for an 85 Ω non-coplanar differential pair on L1/L4 against L2/L3 using `JLC04161H-1080`. The project rule uses `0.123 mm / 0.1524 mm` as the routing value; preserve this stackup selection when ordering.

### Layer Assignments

| Layer | Purpose |
|---|---|
| `F.Cu` | Component side — PCIe pair breakout, M.2 breakout, buck regulator, LEDs. |
| `In1.Cu` | Primary GND reference plane. PERST#/PEWAKE#, the short PRSNT# transition, DAS/DSS#, and the local 3.3 V activity-LED branch pass the automated adjacent-layer screen. |
| `In2.Cu` | Secondary GND reference plane. The 12 V trunk changes between In1/In2 only through screened corridors and passes the adjacent-layer reference audit. |
| `B.Cu` | Secondary routing only where it improves escape/routing; maintain reference continuity when changing layers. |

The formal PCB now contains filled `GND_L2` and `GND_L3` zones on `In1.Cu` and `In2.Cu`. GND return vias are placed around validated high-speed transition corridors, and M.2/J1 ground fanout is connected. PERST#/PEWAKE# descend before the REFCLK tuning area; the short PRSNT# In1 drop is left of every long F.Cu trunk. DAS/DSS# and its 3.3 V LED feed use quiet perimeter corridors. The 0.8 mm 12 V trunk uses three screened In1/In2 transitions to avoid both outer-layer PCIe reference regions. The complete formal board passes `tools/audit_reference_continuity.py` with zero findings.

## 2. Routing Rules

### PCIe Differential Pairs

- Follow `DESIGN.md` Section 5 (Pin Map) for lane numbers and P/N polarity.
- Keep each differential pair together from connector breakout to connector breakout.
- Avoid unnecessary vias. If a pair changes layers, both members of the pair change layers together.
- Add nearby GND stitching vias around layer transitions and connector breakouts.
- Keep pair spacing consistent except where fanout geometry forces short local changes.
- Keep REFCLK away from the buck regulator switching node and from noisy power loops.
- Match P/N length within each pair during final routing. Do not over-focus on lane-to-lane matching before the physical route exists.
- The formal nine-pair route uses `0.123 mm` copper width with approximately `0.1524 mm` long-run copper gap for `PER0/1/2/3_P/N`, `PET0/1/2/3_P/N`, and `REFCLK_P/N`, based on the selected JLCPCB stackup. Short connector, via, and corner fanouts may open the pair locally, but may not reduce the project clearance.
- Layer changes are paired and symmetric within each P/N pair. The current `PER0/1` candidates use two through-via transitions per conductor; `PER2/3` remain on F.Cu and use no vias.
- The RX x4 candidate currently measures `0.000 mm`, `0.093 mm`, `0.000 mm`, and `0.001 mm` P/N copper-length skew for `PER0`, `PER1`, `PER2`, and `PER3`, respectively. These are routing-stage measurements, not a waiver of the final complete-board skew review.
- The jointly validated TX/REFCLK candidate moves J2, its locating features, the 2280 standoff, and all four M.2 decoupling capacitors 3.0 mm right as one mechanical group. The formal PCB remains at the prior placement until the complete nine-pair route passes.
- J2-to-J1 pair ordering is reversed around the board boundary, so a single-layer TX/REFCLK route necessarily crosses. The candidate resolves this with symmetric, staggered layer transitions in the central routing area while keeping both inner layers solid GND.
- Candidate P/N copper-length skew is `0.000 mm` for REFCLK, `0.081 mm` for each of `PET0/1/2`, and `0.000 mm` for `PET3`. The seven candidate DRC messages are footprint-library availability warnings, not route geometry violations.
- The 3.0 mm right shift leaves the 2280 standoff outer edge about 3.0 mm inside the current right board edge. If later routing or assembly clearance needs more room, the M.2 group may move farther right and the board may extend only to the right; maximum height and the PCIe insertion profile remain locked.
- The first nine-pair overlay is not an accepted route. It proves the RX and TX candidates cannot simply be superimposed: the narrow neck must have an explicit per-layer corridor assignment before local tuning.
- The four-layer route uses a separate `RX_COMBINED` topology: nested F.Cu escapes below J2, staggered paired transitions, and target-ordered B.Cu trunks. The complete nine-pair route is now imported into the formal PCB and has `0` route geometry DRC violations.
- Joint-candidate RX P/N skew is `0.028 mm`, `0.010 mm`, `0.019 mm`, and `0.011 mm` for `PER0` through `PER3`. The existing TX/REFCLK values remain `0.000 mm` for REFCLK, `0.081 mm` for `PET0/1/2`, and `0.000 mm` for `PET3`.
- Long high-speed runs are `0.123 mm` wide. RX uses `0.100 mm` only in the short B.Cu via-to-coupled-pair taper. JLCPCB lists 0.10/0.10 mm as a supported 1 oz process limit and 0.09/0.09 mm for multilayer boards, but the 0.100 mm neck is deliberately kept short and is not treated as a uniform 85 Ω section.
- In this candidate only, `COUT1/COUT2` move to the upper buck area at `(14.0, 3.0)` and `(18.0, 3.0)` mm to clear the J2-to-neck route. The existing TX/REFCLK candidate remains geometry-clean with that placement. Final power-loop placement still requires the complete buck routing review.
- For the next combined pass, F.Cu is reserved through the neck for the four reordered REFCLK/`PET0/1/2` bundles. B.Cu is the proposed neck corridor for the four RX bundles plus `PET3`; all five must be packed above the neck edge with project clearance intact.
- A 12.0 mm M.2-group shift with a 9.0 mm right-edge extension was tested and rejected. TX/REFCLK lost its clean DRC result before RX was added, so increasing board length is not currently justified.
- A six-layer alternative may be evaluated only after approval. Its purpose would be to preserve two uninterrupted GND reference layers while separating RX and TX routing; it is not permission to route PCIe signals across split power planes.
- J2's lower shell pad and locating hole block a straight F.Cu escape below the socket. Remaining pair breakouts should use staggered vias immediately left of J2 where needed; do not force traces through the shell pad, locating hole, or the raised lower-board edge near the J1 transition.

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

### Routing-Stage (Current)

The current stage is a production-oriented placement/mechanical baseline with an ERC-clean schematic. It is not yet a routed production PCB.

**Enabled checks:**
- Shorts
- Copper clearance
- Solder-mask bridge
- Copper-to-board-edge clearance
- Board outline validity
- Text/silkscreen manufacturing checks
- Hole and pad geometry checks

**Current result:**
- `0` geometry/clearance violations.
- `4` unconnected items after routing the high-speed pairs, primary power, grounds, activity LED, PEDET, and most buck support nets. DRC therefore does **not** pass yet.
- `unconnected_items` is enabled as an error so unfinished routing cannot be mistaken for production-ready status.

### Production-Stage (Before Fabrication)

- Re-enable or resolve `lib_footprint_mismatch`.
- Replace review placeholders with final verified footprints.
- Route all nets.
- Run DRC and reach 0 errors / 0 warnings, except any explicitly documented fabrication-approved edge-finger rule exceptions.

## 6. Manufacturing Notes

- Active edge fingers require a confirmed JLCPCB/JLC gold-finger process.
- Hard gold finish is preferred for repeated insertion cycles.
- ENIG-only finish is acceptable as a low-cycle prototype option only if explicitly accepted.
- Edge-finger bevel/chamfer remains the preferred production treatment. JLCPCB specifies a default 30° bevel and at least 0.6 mm copper-free bevel depth for a 1.6 mm board; this board's 38 mm short dimension still needs JLC acceptance or panelization under their 50 mm x 50 mm chamfer note.
- Before fabrication: confirm vendor stackup, 85 Ω differential geometry, gold-finger/bevel capability, and all DRC exclusions.
- Before ordering: generate and review Gerbers, drill files, impedance/fab notes, BOM, and assembly data.
- Component placement, M.2 placement side, and power/LED placement may be optimized inside the locked outline.
