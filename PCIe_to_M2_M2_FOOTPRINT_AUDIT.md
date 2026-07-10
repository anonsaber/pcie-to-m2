# M.2 Socket Footprint Audit

This document tracks the TE `1-2199230-5` / LCSC `C590854` M.2 M-key socket footprint before it replaces the current PCB review placeholder.

## Current Status

- A production-candidate KiCad footprint has been generated from the LCSC/EasyEDA package data.
- The candidate is not BOM-locked yet.
- The candidate has replaced the previous `J2` review placeholder on `PCIe_to_M2.kicad_pcb` for the current placement review.
- The board placement uses the candidate footprint rotated into the vertical M.2 connector orientation and keeps the original x4, sideband, power, and ground net mapping.
- The candidate still needs a second check against the TE customer drawing, real connector orientation, and a JLCPCB/JLC BOM/CPL upload check before BOM lock.

## Files

- Source package data: `datasheets/easyeda/C590854_components.json`
- Supplemental TE family drawing copy: `datasheets/te/TE_2199230_customer_drawing_sparkfun.pdf`
- Candidate KiCad footprint: `Production.pretty/TE_1-2199230-5_M2_M-Key_4.2mm_LCSC_C590854.kicad_mod`
- KiCad SVG export: `audit/footprint_svg/TE_1-2199230-5_M2_M-Key_4.2mm_LCSC_C590854.svg`
- Clean discussion preview: `audit/footprint_svg/TE_1-2199230-5_M2_M-Key_4.2mm_LCSC_C590854_clean.png`

## Imported Geometry Checks

| Item | Imported Result | Comment |
| --- | --- | --- |
| Electrical pads | 67 pads | Pins `1-58` and `67-75`; M-key gap omits `59-66`. |
| Mechanical SMT tabs | 2 pads | Pads `76` and `77`, from the LCSC/EasyEDA footprint data. |
| Locating holes | 2 NPTH pads | Approx. `0.55 mm` and `0.80 mm` drill diameters from source data. |
| Contact pitch | Approx. `0.500 mm` | Matches the M.2 socket pitch direction. |
| Electrical pad size | Approx. `0.300 mm x 1.550 mm` | Imported from source data. |
| Row spacing | Approx. `7.550 mm` | Distance between odd/even pad rows in the imported data. |
| Mechanical tab size | Approx. `1.200 mm x 2.750 mm` | Imported from source data. |

## Interpretation

The source package data is internally consistent with an M-key 67-position socket. KiCad can parse and export the generated footprint, so it is usable for the next PCB placement experiment.

It is still a candidate because a production board should not rely on a single library source for a fine-pitch connector. The TE drawing, LCSC/JLC component availability, solder-paste behavior, and assembly-side constraints still need to agree before the part is BOM-locked.

The current PCB placement required rotating the candidate footprint and rotating its SMD pad geometry so the 0.5 mm pitch pads do not overlap in the board's vertical connector orientation. The generated package's small silkscreen outline also touched the grounded shield tabs after rotation, so that outline is kept as fabrication geometry in the board instance rather than user-facing silkscreen.

## Next Step

Before this footprint can be treated as production-locked:

1. Check pad numbering, insertion side, locating holes, and shield tabs against the TE customer drawing.
2. Confirm the physical connector orientation with a real part or a trusted assembly drawing.
3. Re-check the footprint through JLCPCB/JLCDFM/BOM/CPL upload.
4. Reposition M.2 local capacitors and PEDET parts around the final real pad escape direction if needed.
5. Run DRC and compare the updated discussion export against the previous layout.
