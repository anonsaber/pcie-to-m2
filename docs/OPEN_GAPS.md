# Open Gaps & Release Gates

Single active checklist distinguishing **First-Article Order Blockers** from **Post-First-Article Production Release Gates**.

**Status discipline**: Status may change only with verifiable evidence, explicit owner sign-off, or a recorded failure. Unverified items stay open/blocked and **must not be downgraded** to vague "advisory" or "non-blocking" notes. Post-first-article tests do not block ordering only because hardware must exist first; they remain mandatory for production release.

**Support escalation rule**: Escalate to vendor support **only when preview contradicts public rules** and cannot be resolved via order options or manufacturing files.

## 1. First-Article Order Blockers

| Area | Item | Status | Next Action |
| --- | --- | --- | --- |
| Route A Assembly (Recommended) | `docs/production/TOP_EDGE_PANEL_PLAN.md` §2 five-item gate (`JLC BOM/CPL (Route A only)`) | **BLOCKED (1/5 PASS)**: Item #5 PASS (`2026-12-12`, 14/14 C-numbers & 21/21 Top refs matched, temp stockouts do not trigger swaps); Items #1, #2, #3, #4 OPEN | Upload newly generated CI panel ZIP (with `TOOL1–TOOL4`, `FID1–FID3`, `y=38.5 mm` mousebites) to JLCPCB to verify Items #1, #2, #4; submit order when ready and upload CPL preview to verify Item #3. Unpaid test order `Y12` was cancelled (`2026-12-12`); no active order exists. |
| Route B Assembly (Backup) | Bare PCB + manual assembly (`docs/production/HAND_ASSEMBLY_MANUAL.md`) | **BLOCKED (Backup)** | Only required if Route A conflicts with public JLCPCB rules; requires local stencil/reflow/inspection lock. |
| First-Article Package Release | Final CAM production-proof confirmation + order submission | **PREVIEW_ONLY_NOT_RELEASED** | Lock `JLC04161H-3313`, 1 oz outer / 0.5 oz inner, free `+/-20%` impedance tier, ENIG `1 µin`, no thickness bevel, L1–L4 mapping, and manual CAM production-proof confirmation. |

## 2. Optional Pre-Order KiCad 10 Micro-Tweaks (Pure-Python Audit Findings)

Native KiCad `10.0.6` CI is **PASS** (`ERC 0/0`, `DRC 0 err / 4 baseline H6/H7 warn`, `Parity 0/0`, `BOM 0/0`, `Release 0 err / 1 warn`). Three safe items from the `2026-12-13` `kicad-tools` + `kicad-happy` sweep are already fixed (`CIN1-2`/`CIN2-2` GND vias nudged, `U1` silkscreen widened to `0.15 mm`, `Default`/`Power` clearance raised to `0.127 mm`). Two P0 items require interactive KiCad 10 editing + zone refill (`B`):

1. **Top-edge MLCC flex-crack clearance (`C1–C4`)**: `C1 (34.0, 2.0)` and `C2 (38.0, 2.0)` (`22 µF 16V`, `rot=90°`) sit `~0.55 mm` from the `Y=0` breakaway edge (`C3/C4` at `0.65 mm`). Shift inward `>= 2.0 mm` or rotate `90°` parallel to `Y=0` and relocate the `Y=4.0` GND vias.
2. **`/REFCLK_P` & `/REFCLK_N` via spacing + return-path vias**: `(62.6, 30.6)` and `(63.33, 30.6)` have `0.430 mm` hole-to-hole clearance (`< 0.500 mm` JLCPCB floor) and lack adjacent GND stitching vias at 3 layer transitions. Widen spacing to `>= 0.50 mm` hole-to-hole (`>= 0.80 mm` center-to-center) and add paired GND stitching vias.

## 3. Post-First-Article Production Release Gates (Do Not Block First-Article Order)

| Area | Gate | Verification Requirement |
| --- | --- | --- |
| J2 M.2 Socket (`C601195`) | Physical fit & solderability | Verify soldering, insertion orientation, and 2280 standoff alignment (`H3`). |
| J2 3.3 V Power Pin Sharing | Contact resistance `r_c` & thermal margin | Measure J2 contact resistance, per-pin current across 9× 3.3 V pins, and contact temp rise. Uncertainty band `18.32–27.87 mΩ`; if `r_c < 18.32 mΩ`, derate `<= 2.5 A` or respin. |
| RT8296A Buck (`3.3 V / 3 A`) | Electrical & thermal bring-up (`docs/design/DESIGN.md`) | Measure startup, no-load through `3 A` load regulation, ripple, load-step transient, U1/L1 temp rise, and loop stability. |
| Edge Thickness Screening | Safe slot insertion | Measure active gold-finger thickness per board; only boards within `1.44–1.70 mm` may enter a PCIe slot. |
| Target MT7916 Card | Functional & power validation | Confirm PCIe Gen3 x4 link stability, sustained Wi-Fi power draw, LED (`DACT1`), and no dependency on unrouted USB/BT sidebands. |
| Production Release | Sign-off | Mark package `RELEASED` only after all gates above pass and are recorded. |
