# JLCDFM / JLCPCB Preview Package - 2026-08-18

This package was regenerated from the current formal `PCIe_to_M2.kicad_pcb` after the routing and outline audits passed.

Local validation at generation time:

- ERC: 0 errors, 0 warnings.
- DRC: 0 violations, 0 unconnected pads.
- Adjacent-reference-plane audit: PASS, zero findings.
- PCB/DXF bidirectional outline check: PASS, 28 lines, 5 arcs, closed, 110 x 38 mm.
- Four copper layers: F.Cu, In1.Cu, In2.Cu, B.Cu.
- Drill report: 98 plated holes and 2 non-plated holes.

The upload-ready Gerber/drill ZIP is `PCIe_to_M2_GERBER_DRILL_PREVIEW_2026-08-18.zip`. It was regenerated after the activity-LED polarity correction. BOM and CPL are uploaded separately from `bom/jlc_preview_current/`.

Live JLCPCB preview status on 2026-08-18:

- Four-layer stackup mapping and 85-ohm controlled-impedance option accepted.
- ENIG plus gold fingers accepted; bevel was disabled because the site rejects bevel for this 110 x 38 mm single board.
- Standard PCBA, top-side assembly accepted.
- All 14 consolidated BOM lines and all 21 placements accepted.
- J2 matched `C601195`, Top/90 degrees; pin 1 and insertion direction agree with the UMAX drawing.
- DACT1 matched `C84267`, Top/180 degrees after polarity correction.
- The order flow reached a USD 179.21 five-board quote. Nothing was saved to cart or ordered.

This remains a preview package, not an authorization to order. Before ordering, confirm:

1. J1 x8-mechanical / x4-active edge shape and A/B face orientation.
2. Active x4 hard-gold fingers, copper-free dummy span, and bevel/chamfer acceptance.
3. Physical first-article fit of J2 and the intended M-key module.
4. Re-run BOM stock and placement preview immediately before ordering.
5. JLC04161H-1080 4-layer impedance stackup and 85-ohm differential requirement.
