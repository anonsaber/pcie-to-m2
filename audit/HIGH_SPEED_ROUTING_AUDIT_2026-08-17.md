# High-Speed Routing Audit - 2026-08-17

## Fabrication Basis

- Vendor/process candidate: JLCPCB four-layer `JLC04161H-1080`.
- Order thickness: 1.6 mm nominal; published finished stackup: about 1.52 mm (±10%).
- Copper: 1 oz outer, 0.5 oz inner.
- L1/L4 reference dielectric: 0.0764 mm 1080 prepreg; L2 and L3 remain continuous GND references.
- Target: 85 ohm non-coplanar differential.
- JLCPCB calculator input: 6 mil pair gap.
- JLCPCB calculator result: 4.86 mil trace width.
- Implemented metric rule: 0.123 mm width / 0.1524 mm nominal gap.
- Exception: 0.100 mm width is used only for short RX connector/via fanout sections and is within JLCPCB's published multilayer manufacturing capability.

## Formal PCB Result

- Board: `PCIe_to_M2.kicad_pcb`.
- Archived candidate: `audit/PCIe_to_M2.all_high_speed_jlc1080_candidate_2026-08-17.kicad_pcb`.
- High-speed import DRC: 0 geometry violations; 90 unconnected low-speed/power/GND items.
- Current formal-board DRC after all power, ground, buck-local, activity, PEDET, sideband, and presence routing: 0 violations; 0 unconnected items.
- Current clean discussion plots: `audit/routing_preview_2026-08-18/formal_drc_clean/`.
- Clean plots: `audit/routing_preview_2026-08-17/all_hs_jlc1080/`.

| Pair | P length (mm) | N length (mm) | P/N skew (mm) | Vias P/N |
| --- | ---: | ---: | ---: | ---: |
| REFCLK | 85.799 | 85.799 | 0.000 | 3 / 3 |
| PET0 | 75.564 | 75.645 | 0.081 | 3 / 3 |
| PET1 | 82.964 | 83.045 | 0.081 | 3 / 3 |
| PET2 | 83.964 | 84.045 | 0.081 | 3 / 3 |
| PET3 | 84.297 | 84.296 | 0.000 | 1 / 1 |
| PER0 | 84.420 | 84.448 | 0.028 | 2 / 2 |
| PER1 | 82.535 | 82.525 | 0.010 | 2 / 2 |
| PER2 | 80.033 | 80.014 | 0.019 | 2 / 2 |
| PER3 | 77.766 | 77.755 | 0.011 | 2 / 2 |

REFCLK_P uses four shallow, straight-sided 45-degree trapezoidal tuning bumps instead of the earlier deep triangular detour. The replacement preserves the measured copper lengths (`85.798919 mm` P and `85.799082 mm` N) while removing both the sharp visual V and curved tuning copper.

## Remaining Checks

- The automated screen at `audit/REFERENCE_PLANE_CONTINUITY_AUDIT_2026-08-18.md` passes with zero findings. DAS/DSS#, the 3.3 V activity-LED branch, PERST#/PEWAKE#, PRSNT#, and the rerouted 12 V trunk all avoid the screened adjacent-layer PCIe reference regions.
- Add any further paired GND return stitching identified by that audit.
- Re-run the length audit after all copper, zones, and teardrops are final.
- Preserve `JLC04161H-1080` and the 1 oz outer / 0.5 oz inner copper selection in the JLCPCB order.
- Confirm the fabrication CAM review does not alter the controlled-impedance geometry.
