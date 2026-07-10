# JLC M.2 Socket Overlay Audit

This document records the first geometry comparison between the current TE/LCSC `J2` footprint and downloaded JLC/EasyEDA M.2 socket alternatives.

It updates the earlier screening result: `C19188865` looked attractive by package name, but its pad-number/key-gap pattern does not match the current M-key footprint. `C601195` is now the placed JLC-native J2 candidate.

## 1. Current Baseline

Previous PCB `J2` footprint used as geometry baseline:

- TE `1-2199230-5`
- LCSC `C590854`
- KiCad footprint: `Production.pretty/TE_1-2199230-5_M2_M-Key_4.2mm_LCSC_C590854.kicad_mod`
- Source data: `datasheets/easyeda/C590854_components.json`

Baseline pad-number pattern:

- 69 pads total.
- Missing pads from `1..77`: `59, 60, 61, 62, 63, 64, 65, 66`.
- This is the expected local pattern for the current M-key socket footprint.

## 2. `C19188865` Result

Part:

- SOFNG `PCIE-67P42H`
- JLCPCB `C19188865`
- Source data: `datasheets/easyeda/C19188865.raweasy.json`, `datasheets/easyeda/C19188865.bettereasy.json`

Finding:

- 69 pads total.
- Missing pads from `1..77`: `12, 13, 14, 15, 16, 17, 18, 19`.
- This does not match the current M-key footprint/key-gap pattern.

Decision:

- Do not use `C19188865` as the first replacement candidate.
- Keep it as a paused sourcing lead only until its actual datasheet, key orientation, and EasyEDA footprint are reconciled.
- The temporary KiCad footprint generated from the current TE geometry was removed because it could imply false compatibility.

## 3. `C601195` Result

Part:

- UMAX `91302-42-067RDM`
- JLCPCB `C601195`
- Source data: `datasheets/easyeda/C601195.raweasy.json`, `datasheets/easyeda/C601195.bettereasy.json`
- Manufacturer/JLC drawing: `datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf`
- Rendered drawing pages: `audit/datasheet_png/C601195/page-1.png` through `page-5.png`
- Generated review footprint: `Production.pretty/UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195.kicad_mod`
- Review SVG: `audit/footprint_svg/UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195.svg`

Finding:

- 69 pads total.
- Missing pads from `1..77`: `59, 60, 61, 62, 63, 64, 65, 66`, matching the current TE/LCSC M-key pattern.
- The downloaded EasyEDA data labels both large mechanical shield pads as `76`; for KiCad review the right-side shield pad is mapped to `77` to match the current TE/LCSC convention.
- Relative pad geometry matches the generated KiCad footprint within about `0.0003 mm`, which is below meaningful fabrication/rounding concern for this review conversion.
- Mechanical hole locations match the current footprint class: approximately `x = +/-10.0 mm`, `y = 1.5 mm` in the local footprint coordinate system.
- Drawing sheet evidence supports the part identity:
  - Sheet 1 identifies UMaxconn part family `91302-42-067RXX`, drawing `C-91302-42`, title `M.2 CONN. P=0.5 4.2mm H`, and a 4.20 mm maximum connector height.
  - Sheet 2 shows the 0.5 mm pitch contact field, pin `1`, `2`, `74`, and `75` orientation labels, two locating holes, and the same `91302-42-067RXX` / `C-91302-42` identity.
  - Sheet 4 decodes `91302 - 42 - 067 R X X`: `42` means 4.2 mm height and `067` means 67 contacts; the key-ID table includes `M`.
  - Sheet 5 visually shows all key-ID options and the `M` option matches the M-key gap side expected by the current footprint comparison.

Open concern:

- EasyEDA package title is `CONN-SMD_91302-32-067RDM`, while the part number is `91302-42-067RDM`.
- The downloaded manufacturer/JLC drawing strongly supports the `91302-42-067RDM` identity, so the `32` package-title mismatch is now treated as a library naming/reuse warning rather than a hard blocker.
- It must still be checked in the JLC BOM/CPL preview before BOM lock.

Decision:

- Promote `C601195` to the placed JLC-native M.2 socket candidate.
- The PCB `J2` footprint has been substituted to `Production:UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195`.
- It is not production-locked yet, because final pin-1/front-side insertion review and JLC BOM/CPL acceptance are still open.

## 4. Next Checks

1. Confirm pin-1 orientation and front-side insertion side in the updated PCB and generated previews.
2. Confirm JLC BOM/CPL preview accepts the `C601195` part/package pairing.
3. Keep the corrected C601195 footprint pad orientation and shield-pad silkscreen cleanup synchronized between `Production.pretty` and the placed PCB.
4. If JLC rejects the package mapping, fall back to the TE/C590854 geometry path or choose another JLC-native socket.
