# J2 C601195 BOM/CPL And Pin-1 Check

This document records only the current `J2` M.2 socket check. It does not advance the buck regulator, the full schematic, or the final order package.

## Scope

- Component under check: `J2`.
- Current KiCad footprint: `Production:UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195`.
- Intended production part: UMAX `91302-42-067RDM`, JLCPCB `C601195`.
- Required result before continuing production lock: confirm that JLCPCB BOM/CPL preview matches the intended part and that pin-1/front-side insertion direction is correct.

## Official JLCPCB Part Evidence

JLCPCB's part page for `C601195` identifies the part as:

| Field | Value |
| --- | --- |
| Manufacturer | UMAX |
| Manufacturer part | `91302-42-067RDM` |
| JLCPCB part | `C601195` |
| Package | `SMD,P=0.5mm` |
| Description | `4.2mm 67P Female M.2-M Key Surface Mount, Right Angle With post` |
| Assembly type | SMT Assembly |
| PCBA type | Economic and Standard |
| Key specs | 67P, female, with column, 4.2 mm above board, surface-mount right-angle, M.2-M Key |

This is enough to treat `C601195` as the preferred JLC-native J2 candidate for local design work.

It is not enough to call the footprint production-locked, because the actual JLCPCB order preview still needs to accept our uploaded BOM/CPL row, placement side, and rotation.

## JLCPCB BOM/CPL Format Requirements Used

The local check follows JLCPCB's KiCad export guidance:

- BOM needs at least `Comment`, `Designator`, `Footprint`, and `JLCPCB / LCSC Part #`.
- CPL / centroid needs `Designator`, `Mid X`, `Mid Y`, `Rotation`, and `Layer`, with coordinates in millimetres.
- KiCad's `Ref`, `PosX`, `PosY`, `Rot`, `Side` columns should be renamed to JLCPCB's `Designator`, `Mid X`, `Mid Y`, `Rotation`, `Layer`.

## Local Files Generated For J2 Preview

Files:

- `bom/jlc_preview_j2/PCIe_to_M2_J2_jlc_bom_preview.csv`
- `bom/jlc_preview_j2/PCIe_to_M2_J2_jlc_cpl_preview.csv`
- `bom/jlc_preview_j2/PCIe_to_M2_front_pos_all.csv`
- `bom/jlc_preview_j2/PCIe_to_M2_J2_local_bom_cpl_pin1_precheck.json`

Local J2 BOM row:

```csv
Comment,Designator,Footprint,LCSC Part #,Manufacturer,MFR.Part #
M.2 M-Key socket 4.2mm 67P Right Angle,J2,Production:UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195,C601195,UMAX,91302-42-067RDM
```

Local J2 CPL row:

```csv
Designator,Mid X,Mid Y,Layer,Rotation
J2,22.350000,-14.000000,Top,90.000000
```

KiCad exported J2 placement row used as the coordinate source:

```csv
Ref,Val,Package,PosX,PosY,Rot,Side
"J2","UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195","UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195",22.350000,-14.000000,90.000000,top
```

The JLC CPL file uses the KiCad-exported `PosY=-14.000000`, not the internal PCB-file footprint `y=+14.0`, because JLCPCB's KiCad guidance is based on renaming KiCad's exported POS columns.

## Local BOM/CPL Precheck Result

Status: local precheck passes.

- The BOM row contains `J2` and `LCSC Part # = C601195`.
- The manufacturer and MFR part fields match JLCPCB's official part page.
- The CPL row contains `J2`, top-side placement, and KiCad-exported center/rotation.
- The local files are suitable for a JLCPCB BOM/CPL upload test.

Boundary: this is not the same as JLCPCB server-side confirmation. The real acceptance check is still a JLCPCB BOM/CPL upload or assembly preview showing that `J2` auto-matches to `C601195` with the expected footprint and placement rotation.

## Pin-1 And Front-Side Orientation

Current PCB placement:

| Item | Value |
| --- | --- |
| Ref | `J2` |
| Side | Front / top component side |
| KiCad position | `(22.35 mm, 14.00 mm)` |
| KiCad rotation | `90 deg` |
| JLC CPL center | `(22.350000 mm, -14.000000 mm)` |
| JLC CPL layer | `Top` |
| JLC CPL rotation | `90.000000 deg` |

Important pad centers after the current 90-degree placement:

| Pad | Board X mm | Board Y mm | Interpretation in current drawing |
| --- | ---: | ---: | --- |
| `1` | `26.1249` | `4.7501` | upper/right contact row |
| `2` | `18.5751` | `5.0000` | upper/left contact row |
| `74` | `18.5751` | `23.0000` | lower/left contact row |
| `75` | `26.1249` | `23.2502` | lower/right contact row |
| `76` | `25.3500` | `3.6500` | upper/right shield tab |
| `77` | `25.3500` | `24.3500` | lower/right shield tab |
| `MH1` | `20.8499` | `24.0000` | lower locating post |
| `MH2` | `20.8499` | `4.0000` | upper locating post |

Local conclusion: pin-1/front-side orientation is internally consistent with the placed front-side, vertical M.2 socket review layout. The socket is on `F.Cu` / top side, and the CPL row says `Top`.

Remaining risk: the local EasyEDA package metadata says `CONN-SMD_91302-32-067RDM` while the JLCPCB and drawing identity is `91302-42-067RDM`. The downloaded drawing and JLCPCB part page support `91302-42-067RDM`, so this looks like a library-name reuse warning, but the final JLCPCB upload preview must prove it does not break assembly matching or rotation.

## Status

| Check | Status | Note |
| --- | --- | --- |
| JLCPCB part identity | Pass | Official page matches UMAX `91302-42-067RDM` / `C601195`. |
| JLCPCB assembly support on part page | Pass | Page lists SMT Assembly and Economic/Standard PCBA. |
| Local BOM row | Pass | Contains `J2`, footprint name, and `C601195`. |
| Local CPL row | Pass | Contains `J2`, top layer, KiCad-exported center, and 90-degree rotation. |
| Local pin-1/front-side consistency | Preliminary pass | Internally consistent with the current PCB and review drawing. |
| JLCPCB server-side BOM/CPL preview | Pending | Requires actual upload to JLCPCB order/BOM tool. |
| Production lock | Not locked | Do not lock J2 until JLC preview and physical insertion direction are confirmed. |

## Next Action

Before continuing full schematic or buck replacement work:

1. Upload the J2 BOM/CPL preview files, or the next full-order BOM/CPL package, to JLCPCB's BOM/CPL preview.
2. Confirm that `J2` auto-matches to `C601195`.
3. Confirm preview side is top/front.
4. Confirm the displayed rotation matches the connector's real insertion direction.
5. If the preview is ambiguous, compare against an actual `91302-42-067RDM` connector photo/sample before production lock.

## Sources

- JLCPCB `C601195` part page: https://jlcpcb.com/partdetail/UMAX-91302_42067RDM/C601195
- JLCPCB KiCad BOM/CPL export guide: https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad
- JLCPCB pick-and-place file guide: https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly
- Local drawing: `datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf`
- Local precheck JSON: `bom/jlc_preview_j2/PCIe_to_M2_J2_local_bom_cpl_pin1_precheck.json`
