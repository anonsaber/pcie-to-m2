# PCIe x4 to M.2 M-Key Routing Suggestions

This document records non-mandatory routing ideas for later real PCB routing.

It is a discussion aid, not a rule authority. The binding documents remain:

- `PCIe_to_M2_REQUIREMENTS.md`
- `PCIe_to_M2_PINMAP.md`
- `PCIe_to_M2_LAYOUT_RULES.md`
- `PCIe_to_M2_DRC_POLICY.md`

## 1. What The Reference Adapter Suggests

The reference adapter is useful as layout inspiration, not as a circuit to copy.

Useful patterns:

- Keep the buck regulator, inductor, input capacitors, output capacitors, feedback parts, and compensation parts as a compact power island.
- Keep LED circuits and small sideband passives in low-speed edge areas.
- Put M.2 local decoupling capacitors near the M.2 socket power pins, but avoid filling the connector escape path.
- Let PCIe high-speed traces travel as grouped, smooth differential paths away from the buck switching area.
- Use the back side and inner reference planes when that gives cleaner high-speed routing.

Things not to copy blindly:

- Do not add the large visible bulk capacitor unless a later power review proves it is needed.
- Do not add every debug LED from the reference board unless we decide the extra visibility is worth the space.
- Do not copy trace widths or spacing from photos; final values must come from the selected PCB stackup.

## 2. Suggested Placement Direction

- Treat the buck area as a small power island on the left/lower-left side of the board.
- Keep the buck SW node and inductor away from the PCIe pair fanout corridor.
- Keep the M.2 socket and 2280 standoff aligned to the mechanical intent before detailed routing begins.
- Keep the four M.2 decoupling placeholders as a compact group near the lower side of the M.2 socket.
- Keep only the ACT LED by default; place `R_ACT` and `D_ACT` as a close pair.
- Leave the broad middle-to-bottom path between the M.2 socket and PCIe edge as clean as possible for differential routing.

## 3. Suggested High-Speed Routing Approach

- Route from the PCIe edge and M.2 socket breakouts toward each other, then join in the cleanest middle corridor.
- Route each P/N pair together at all times.
- Route all four PCIe lanes for the board design. A module using fewer lanes does not change the board-level x4 routing target.
- Prefer short direct routes over decorative symmetry.
- Avoid passing PCIe pairs through the buck island, the inductor area, or the SW node area.
- If a pair changes layers, change both P and N together and add nearby GND stitching vias.
- Keep REFCLK especially far from the buck switching node.
- Use 45-degree or smooth curved routing, not arbitrary long diagonal shortcuts.
- Do P/N length matching after the main route exists; do not spend early effort on serpentine tuning before the topology is clean.

## 4. Suggested Layer Use

Initial 4-layer intent:

- `F.Cu`: components, short breakouts, local power, short sideband routing.
- `In1.Cu`: mostly continuous GND reference.
- `In2.Cu`: +3.3 V distribution with GND areas as needed.
- `B.Cu`: secondary PCIe routing and escape where it reduces crossings.

If the final route is difficult:

- Consider routing some PCIe pairs on `B.Cu` with continuous GND reference underneath.
- Keep layer transitions paired and symmetric for P/N.
- Add GND via stitching near connector breakouts, layer changes, and board-edge return-current discontinuities.

## 5. Suggested Power Routing Approach

- Bring PCIe +12 V into the buck with a wide trace or pour.
- Keep the buck input loop short: +12 V pin, input capacitors, and GND return should be close.
- Keep the SW copper small and local to U1 and L1.
- Route the buck output to the M.2 +3.3 V pins with enough copper area for the 3 A first-prototype budget.
- Use local M.2 decoupling vias with short GND returns.
- Add more capacitance only if the final buck design or installed-module power rail review needs it.

## 6. Suggested LED And Sideband Approach

- Keep `D_ACT` and `R_ACT` close together.
- Route DAS/DSS# as a low-speed signal; it should not cross the high-speed pair corridor unless necessary.
- Keep PEDET and other sideband passives near the M.2 socket side, but outside the main PCIe pair escape region.
- Optional debug LEDs may be added as DNP footprints only if they do not crowd PCIe routing or M.2 assembly space.

## 7. Suggested Real-Routing Sequence

1. Lock the latest outline intent and mechanical holes, allowing only documented J1-region horizontal adjustment within the approved `2-3 mm` window.
2. Replace review footprints with verified production footprints.
3. Confirm the final PCB stackup and calculate 85 ohm differential geometry.
4. Place and check M.2 socket, PCIe edge fingers, and standoff first.
5. Place the buck power island and M.2 decoupling group.
6. Route +12 V, buck local loops, +3.3 V distribution, and GND stitching.
7. Route sideband and LED circuits.
8. Route PCIe data pairs and REFCLK with controlled-impedance constraints.
9. Run DRC/ERC and inspect the discussion image after each major placement/routing pass.

## 8. Open Choices For Later Review

- Whether the final M.2 socket remains front-side or moves back-side for routing.
- Whether four M.2 local capacitors are enough after the final +3.3 V rail geometry is known.
- Whether any optional debug LEDs should exist as DNP footprints.
- Whether the x8 mechanical edge or active x4 finger span needs the allowed 2-3 mm horizontal adjustment.
- Whether any J1-region `Edge.Cuts` change also needs a synchronized DXF update in the same pass.
- Whether the final AX3484ESA / C211632 values, footprint, thermal copper, and JLC/LCSC parts remain acceptable after BOM/availability and installed-module peak-current review.
