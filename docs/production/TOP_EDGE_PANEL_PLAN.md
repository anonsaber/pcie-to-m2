# Route A Top-Edge Process Strip Plan (`99.3 × 70.25 mm`)

Recommended first-article assembly path: add a **`W >= 32 mm` single top-edge process strip** opposite the J1 gold fingers (`y ∈ (38.25, 70.25]` top-view / `KiCad Y ∈ [-32.25, -0.25)`), reaching JLCPCB's `70 × 70 mm` SMT minimum while keeping J1 completely untouched. Generated deterministically by `tools/generate_panel.py` into gitignored `fabrication/panel_top_edge/`.

## 1. Geometry & Clearance Proof
- **Panel dimensions**: `99.3 × 70.25 mm` (`38.25 mm` design + `32.0 mm` top process strip).
- **Finished board height**: `38.5 mm` hard limit (`y=38.5 mm` = `KiCad Y=-0.5 mm`, eating `0.25 mm` of the empty strip).
- **Built-in panel features** (verified by `tools/generate_panel.py` & `tools/check_docs_and_invariants.py` PASS; excluded from BOM/CPL):
  1. **Tooling holes (`TOOL1–TOOL4`)**: 4× Ø2.0 mm NPTH at `(5.0, -27.0)`, `(94.3, -27.0)`, `(5.0, -5.0)`, `(94.3, -5.0)`.
  2. **Asymmetric optical fiducials (`FID1–FID3`)**: 3× Ø1.0 mm `F.Cu` + Ø2.0 mm `F.Mask` (no paste) at `(12.0, -27.0)`, `(87.3, -27.0)`, `(12.0, -5.0)` — the sole permitted intentional copper exception in the process strip (whitelisted in `tools/generate_panel.py::verify_panel_copper_clean`).
  3. **Depaneling slots & mousebites (`MB1–MB3`)**: 4× `2.0 mm` `BOARD_OUTLINE` (layer `11`) routing slots at `0.50–2.50 mm` above the `38.25 mm` top edge (historical KiCad `Y ∈ [-2.5, -0.5]`), leaving 3× `6.0 mm` tabs (`X ∈ [12.0, 18.0]`, `[46.65, 52.65]`, `[81.3, 87.3]`), each with 5× Ø0.50 mm NPTH mousebites at `0.60 mm` above the top edge (`Y=+0.60` in `.epcb2`, hole inner edge `+0.35 mm`, clearing `In1/In2` GND fill at `-0.2500 mm` by `0.6000 mm >= 0.50 mm`).

| Layer | Nearest Copper (KiCad Y) | Clearance to `Y=-0.5` Saw Line | Worst-Case After `±0.2 mm` Route Tol. | Nearest Feature |
| --- | --- | --- | --- | --- |
| `F.Cu` / `B.Cu` | `+0.4000 mm` | `0.9000 mm` | `0.7000 mm` | Via ring `@(29.500, 0.700)`, `r=0.300` |
| `In1.Cu` / `In2.Cu` | `+0.2500 mm` | `0.7500 mm` | `0.5500 mm` (`>= 0.50 mm` PASS) | Inner GND zone fill top edge |

## 2. Five-Item PASS Gate (All 5 Required to Unlock Route A)

| # | Gate Requirement | Status (`2026-12-13`) | Evidence / Remaining Action |
| --- | --- | --- | --- |
| 1 | Order preview shows `>= 70 × 70 mm` panel and `99.3 × 38.5 mm` finished board | **OPEN** | Export Gerber from `fabrication/panel_top_edge/PCIe_to_M2_panel.eprj3` and archive preview + CAM proof |
| 2 | Preview confirms strip/slots do not touch J1; `>= 0.5 mm` copper clearance holds | **PARTIAL** | Local `generate_panel.py` & `check_docs_and_invariants.py` PASS (`0` strip copper); order-side preview pending |
| 3 | Server-side BOM/CPL overlay (C-number, Top side, rotation, pads, paste) | **OPEN** | Submit PCB order when final, link on `jlc-smt.com/order`, upload `PCIe_to_M2_current_jlc_cpl_preview.csv` |
| 4 | Tooling holes & fiducials verified clear of J1/gold fingers | **OPEN** | Confirm built-in `TOOL1–TOOL4` / `FID1–FID3` in JLCPCB order/CAM preview |
| 5 | Live verification of 14 BOM C-numbers, extended fees, auto-match (stock not a gate) | **PASS** (`2026-12-12`) | 14/14 C-numbers & 21/21 Top refs matched; PCB ~¥288.16 / SMT ~¥449.92 (5 pcs); unpaid test order `Y12` cancelled |

Current Route A status: **`1/5 PASS` — BLOCKED** until Items #1–#4 close.
