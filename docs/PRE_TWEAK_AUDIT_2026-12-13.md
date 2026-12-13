# Pre-Tweak Static Audit Report (2026-12-13)

- **Audit Date**: `2026-12-13`
- **Target Revision**: `main` @ `28873f1` (`PCIe_to_M2.kicad_sch`, `PCIe_to_M2.kicad_pcb`)
- **Tools Run (Pure-Python, Non-KiCad Static Analysis)**:
  1. `2AMLogic/kicad-tools` (`kct check PCIe_to_M2.kicad_pcb --mfr jlcpcb --layers 4`, 88 rules)
  2. `aklofas/kicad-happy` (`analyze_schematic.py`, `analyze_pcb.py`, `analyze_thermal.py`, `analyze_emc.py --standard fcc-class-b`, `cross_analysis.py`)
- **Note**: This report covers pure-Python static checks only and does **not** replace native KiCad 10 ERC/DRC (which now run automatically via `.github/workflows/kicad-review.yml` and `.github/workflows/repo-gates-kicad10.yml`).

---

## Baseline Health Summary

| Metric | Result | Source |
|---|---|---|
| Routing completeness | `34 / 34` nets routed (`0` unrouted) | `kicad-happy` (`analyze_pcb.py`) |
| Min trace width | `0.1575 mm` (PASS, JLCPCB 4L standard) | `kicad-happy` (`dfm_summary`) |
| Min trace spacing | `0.1524 mm` (PASS, JLCPCB 4L standard) | `kicad-happy` (`dfm_summary`) |
| Min drill / annular ring | `0.30 mm` / `0.15 mm` (PASS) | `kicad-happy` (`dfm_summary`) |
| Board dimensions | `99.3 × 38.0 mm` | `kicad-happy` (`dfm_summary`) |

---

## P0 — Recommended Fixes Before Re-Ordering

| # | Item | Exact Location (KiCad mm) | Finding | Recommended Action |
|---|---|---|---|---|
| 1 | Top-edge MLCC flex-crack hazard (`C1`, `C2`, `C3`, `C4`) | `C1 (34.0, 2.0)` rot `90°`, `C2 (38.0, 2.0)` rot `90°`, `C3 (42.0, 2.0)` rot `-90°`, `C4 (46.0, 2.0)` rot `-90°` | `C1/C2` (22µF 16V) pad top edge sits `~0.55 mm` from `Y=0` (courtyard `0.05 mm`), oriented perpendicular to the Route A `Y=0` mousebite breakaway edge; `C3/C4` sit `0.65 mm` from edge. | Shift `C1–C4` inward to `≥2.0 mm` from `Y=0`, or rotate `90°` parallel to the depaneling edge. |
| 2 | **[FIXED]** Via-at-pad-edge solder wicking (`CIN1-2`, `CIN2-2`) | `(6.000, 17.300)`, `(6.000, 20.400)` (`/GND`, drill `0.30 mm`) | Drill edge to pad soldermask aperture is `0.025 mm` (`< 0.100 mm` minimum soldermask dam); reflow solder can wick into the via. | **Fixed in repo**: moved `/GND` vias `(6.0, 17.3) → (6.15, 17.15)` and `(6.0, 20.4) → (6.20, 20.40)` with connected `F.Cu` `/GND` segments updated (nearest non-GND copper `≥0.80 mm`). |
| 3 | `/REFCLK_P` & `/REFCLK_N` via spacing + return-path vias | `(62.965, 30.600)` and 3 layer-transition points | Different-net hole-to-hole clearance is `0.430 mm` (`< 0.500 mm` JLCPCB standard floor, EQ risk); `kicad-happy` EMC (`RP-001`) flags 3 transitions on `/REFCLK_P` & `/REFCLK_N` lacking a GND stitching via within `1.0 mm`. | Increase `/REFCLK_P`–`/REFCLK_N` via spacing to `≥0.50 mm` hole-to-hole (`≥0.80 mm` center-to-center for `0.30 mm` drill) and add paired GND stitching vias adjacent to layer transitions. |

---

## P1 — Worth Cleaning Up During Micro-Tweaks

| # | Item | Exact Location (KiCad mm) | Finding | Recommended Action |
|---|---|---|---|---|
| 4 | `U1` silkscreen width/clearance & `J1`/`J2` Pin-1 markers | `U1 (7.7, 14.4)`, `J1 (48.65, 34.0)`, `J2 (22.125, 24.0)` | `U1` silkscreen stroke `0.12 mm < 0.15 mm`, silk-to-pad `0.139 mm < 0.18 mm`; `J1`/`J2` have no silkscreen Pin-1 marker within `2.5 mm`. | **Partially fixed in repo**: thickened `U1` Pin-1 `F.SilkS` circle stroke `0.12 → 0.15 mm`; `J1`/`J2` Pin-1 markers remain optional in KiCad. |
| 5 | Same-net acute copper slivers (6 locations) | `/PER1_N (33.714, 28.648)` (`0.0112 mm`) & `(33.733, 28.666)` (`0.0546 mm`); `/PER0_N (35.610, 30.116)` (`0.0546 mm`); `/GND (15.102, 3.696)` & `(18.798, 3.696)` (`0.0914 mm`); `/EN (4.901, 3.516)` (`0.0675 mm`) | Same-net narrow copper gaps below etch floor (acid-trap / sliver risk, not electrical shorts). | Clean up trace entry angles / teardrop junctions at those 6 coordinates. |
| 6 | **[FIXED]** Board netclass clearance floor | Board Setup (`Default`, `Power`) | Netclass minimum clearance is `0.100 mm` (`< 0.1016 mm` = 4 mil JLCPCB 4L floor). Actual copper spacing is `0.1524 mm`. | **Fixed in repo**: raised `Default` and `Power` clearance `0.100 → 0.127 mm` (5 mil) in `PCIe_to_M2.kicad_pro`. |
| 7 | Advisory thermal / EMC / testability items | `U1 pad 9`, `/PEWAKE#`, `/PERST#` | `U1` thermal pad has 5 nearby GND vias (2 directly inside tight zone); `/PEWAKE#` (`48%`) and `/PERST#` (`57%`) cross reference-plane gaps (low-speed sidebands); `0/34` dedicated test points. | Optional: add thermal vias under `U1` EP if room allows and patch GND pour under `/PEWAKE#` & `/PERST#`. |

---

## P2 — Verified Expected Design or Tool False Positives (Waivable)

- **`edge_clearance_zone` (534) & `edge_clearance_pad` (`J1` A11/A12/B11/B12)**: Expected PCIe edge-finger geometry and intentional copper zones.
- **`fiducials_missing` (`FD-001`)**: Single-board file intentionally omits fiducials; Route A top-edge panel (`tools/generate_panel.py`) supplies 3 asymmetric global fiducials (`FID1–FID3`).
- **`DC-002` (No decoupling cap within 10 mm of `U1`)**: False positive — `CIN1 (3.4, 18.0)` sits `5.6 mm` from `U1 (7.7, 14.4)`.
- **`SS-001` (Missing MPN field)**: Repo tracks parts via LCSC C-numbers (`bom/jlc_bom.csv`) rather than generic MPN fields; 21/21 designators verified matched on JLCPCB BOM portal (`2026-12-12`).

---

## Real KiCad 10.0.6 CI Verification (2026-12-13)

Executed automatically on GitHub Actions using official `kicad/kicad:10.0.6-full`:

- **`KiCad review` (`Cameronrlewis/kicad-review@v1`, Run `49062614598`, `28873f1 → 3091b94`)**:
  - `ERC`: **PASS** (`0` errors, `0` warnings)
  - `DRC`: **PASS** (`0` errors, `4` baseline warnings, `0` new)
  - `Schematic/board parity`: **PASS** (`0` errors, `0` warnings)
  - `BOM fields`: **PASS** (`0` errors, `0` warnings)
  - `Release package`: **PASS** (`0` errors, `1` warning, `0` new)
  - Offline interactive HTML report artifact: `kicad-review-28873f1-3091b94-pass.html`
- **`Repo Gates & KiCad 10 Panel Build` (Run `49061553214`, `main` @ `774c7df`)**:
  - All 8 repository gates (`audit_announce_*`, `audit_manufacturing_claims.py`, `audit_document_drift.py`, `audit_documented_bom.py`, `verify_schematic_pcb_parity.py`, `verify_export_ready.py`) **PASS**.
  - `tools/generate_panel.py` + `tools/verify_panel_outline.py` **PASS** (`19` routing-slot/strip edges + `10` panel footprints: `4` tooling, `3` fiducials, `3` mousebite tabs), artifact `panel-top-edge-kicad10-774c7dfa...` uploaded.
