# Negative Results & Anti-Prior Constraints

High-density lookup of real hardware, DFM, KiCad, and CI failures already hit in this repository. Do not re-try rejected paths. Full historical evidence lives in git history (`b7e80c6`).

## Hardware, Layout & DFM Anti-Priors

| Rejected Path | Real Root Cause | Replacement / Mandatory Rule |
| --- | --- | --- |
| Rectangular panel outline replacing all `Edge.Cuts` (`DFMP2611070668`, `archive/kicad-10-baseline` era) | Erased J1 PCIe key notch and M.2 release cutouts; unmanufacturable | Retain all original `BOARD_OUTLINE` (layer `11`, formerly `Edge.Cuts`) arcs/lines except top `Y=0`; enforce via `tools/generate_panel.py` |
| Dual-edge process rails (bottom + top) | Bottom rail collides with J1 PCIe gold-finger insertion edge | Route A uses **top-edge only** (`W >= 32 mm`, opposite J1) |
| Saw line at `y=38.2 mm` (`KiCad Y=-0.2`) | `In1.Cu`/`In2.Cu` GND fill sits at `Y=0.2005 mm`; net clearance after `±0.2 mm` routing tolerance was `0.4005 mm < 0.50 mm` | Offset saw line to `y=38.5 mm` (`KiCad Y=-0.5`); worst-case `In1/In2` clearance is `0.7005 mm` (`0.5005 mm` after `±0.2 mm`) |
| Full-width V-cut separation along `y=38` | `y=38` edge is non-linear (M.2 release notches + steps); V-cut cannot bridge cutouts, and `±0.4 mm` V-cut worst-case reaches `38.4 mm` with `0.6–1.0 mm` dome | Use routing slots + 3× `6.0 mm` breakaway tabs with 5× Ø0.50 mm NPTH mousebites (`tools/generate_panel.py`) |
| Placing copper/gold/solder-mask-open pads on x8-only J1 dummy area | Violates insulation/no-copper rule for unused x8 mechanical extension | Keep x8-only dummy region 4-layer copper-free and unplated; verify via `tools/audit_j1_dummy_no_copper.py` |
| Thickness bevel on J1 gold fingers for first article | PCIe CEM requires `20° ±5°` while JLCPCB standard is `30°/45°` | First article uses **no thickness bevel** (accepted deviation; low insertion count, slow straight insertion, check burr/thickness `1.44–1.70 mm`) |
| `JLC04161H-1080` stackup or paid `+/-10%` impedance tier | Superseded by owner decision; wrong trace geometry (`0.123 mm` / `0.145 mm`) | Lock `JLC04161H-3313` (`0.1575 mm` W / `0.1524 mm` gap) and free `+/-20%` order tier |
| `L1 = 10 µH` (`Isat 5.0 A`) or `3.3 µH` (`ILpeak 4.07 A`) | `10 µH` fell below `6.4 A` max current limit; `3.3 µH` exceeded `3.8 A` min CL at 3 A load | Lock `CKST0605-6.8uH/M` (`C3002649`, `Isat 7.0 A`, `ILpeak = 3.52 A` nominal; `+9.4%` margin over `6.4 A` max CL / `~2.0×` over nominal `ILpeak`) |
| `AX3484ESA` (`C211632`) buck IC | Out of stock in JLCPCB assembly catalog | Replaced with pin-compatible `RT8296AHZSP` (`C259730`), `75 kΩ / 24 kΩ` FB divider, `13 kΩ / 3.3 nF` comp |
| Raw KiCad `U1` rotation `0°` or `90°` in JLC CPL | JLCPCB SMT 3D model is rotated relative to KiCad footprint; `90°` puts pin 1 on opposite corner | Keep `0°` in KiCad PCB; apply `U1 = 270°` override in `tools/generate_jlc_bom_cpl.py::JLC_CPL_ROTATION_OVERRIDES` |
| Assuming J2 3.3 V current sharing is safe at all contact resistances | Model assumes `r_c = 30 mΩ` (no vendor spec); remediation ⑫ loses margin if `r_c < 18.32 mΩ` | Must measure J2 contact resistance, per-pin current, and temp rise on first article; derate `<= 2.5 A` or respin if `r_c < 18.32 mΩ` |
| Repouring zones (`--refill-zones` / `--check-zones`) in panel mode | Inner GND zone outlines overhang `0.5 mm` past board frame and would flood into the process strip | Panel mode must omit `--refill-zones`/`--check-zones` (`tools/package_gerber_preview.py::run_drc_gate`) |
| Script-moving signal vias (`/REFCLK_P/N`) without zone refill (`archive/kicad-10-baseline` era) | Pre-filled `In1/In2` GND zone antipads remain at old coordinates, shorting moved signal vias to GND | Never move signal vias/footprints across pre-filled `In1`/`In2` zones without rebuilding copper regions (`pcb_PrimitivePour.rebuildAllCopperRegions`) |
| Splitting outer-layer (`F.Cu`/`B.Cu`) EasyEDA Pro `SAFE` pour clearance to `0.49 mm` | `0.49 mm` pour-to-track/pad clearance blocks dense GND pads/thermal necks on `rebuildAllCopperRegions()`, causing `Connection Error: GND (23)` | Keep all 4 GND pours (`ie1067`–`ie1070`) on `SAFE: default` (`7.874 mil = 0.200 mm` pour clearance, `5 mil = 0.127 mm` base clearance) + `COPPER: copper0` (`0.500 mm` spokes) |
| Asking JLCPCB support preemptively or substituting OOS parts | Owner policy: do not escalate unless preview contradicts public rules; temp stockouts do not trigger part swaps | Keep exact 14 LCSC C-numbers; escalate to support only on confirmed rule conflict |
| "Fixing" the JLCPCB DFM warnings by adding holes/pads to J1 or NPTH | `DFMP2611090679` baseline dispositions: `30` lost-PTH warnings are the J1 double-sided gold fingers (correctly hole-free) and `8` PTH-no-Pad warnings are the intentional NPTH holes (correctly pad-free); in `.eprj3` panel previews, `23` NPTH drills × `4` copper layers produce `92` `0 mm` annular-ring DFM items | Never add drill holes to J1 gold fingers and never add copper pads to NPTH holes to silence those items |
| Resizing the Ø0.30/Ø0.60 signal vias to clear the `200` annular-ring DFM warnings | Those vias are misread as THT by the DFM checker; they are as-designed through vias associated with the `85 Ω` routing | Accept the annular-ring warnings as-is; do not resize or re-plate the Ø0.30/Ø0.60 vias |

## Tooling & CI Anti-Priors (Historical `archive/kicad-10-baseline` Era)

| Rejected Path | Real Root Cause | Replacement / Mandatory Rule |
| --- | --- | --- |
| GitHub Actions `container: kicad/kicad:10.0.6-full` | Non-root container UID mismatches `/__w/_temp` host UID, causing `EACCES` in `actions/checkout` | Run job on `ubuntu-24.04` host and invoke KiCad via `docker run -u "$(id -u):$(id -g)"` |
| Unconditional `wx.App(False)` in headless Linux scripts | Crashes with `Unable to access the X Display` inside Docker CI | Guard `wx.App` on `sys.platform == "darwin" or os.environ.get("DISPLAY")` |
| Using post-`v1` keys (`fab_limits`, `check_limits`, `[downloads]`, `[design]`) with `kicad-review@v1` | `@v1` rejects unknown TOML keys and fails closed | Restrict `kicad-review.toml` strictly to `@v1` schema (for `archive/kicad-10-baseline` historical CI) |
| Relying on `apt` KiCad in Debian 12 sandbox | Debian 12 ships KiCad 6.0.11 (cannot open KiCad 10 `20260206` files, no `kicad-cli`) | Run pure-Python audits locally; run native KiCad 10 gates in GitHub Actions |
