# Production & Manufacturing Policy (`PCIe_to_M2`)

## 1. Readiness Status & EasyEDA Pro (`.eprj3`) SSoT
- **Package Status**: `PREVIEW_ONLY_NOT_RELEASED` (until Route A 5-item gate or Route B backup closes).
- **Order SSoT (2026-12-23)**: Native redraw (`experiments/native-redraw/prototype/`) is the **sole candidate for native ordering** once remaining audit blockers close. `PCIe_to_M2_readonly_baseline/PCIe_to_M2.eprj3` (migrated from KiCad `10.0.6` `archive/kicad-10-baseline`) is **read-only reference only** and prohibited for native ordering. Route A vs Route B remains **OPEN** pending coupon verification on `JLC04161H-3313`/panel.
  - `SCH_Drc` & `PCB_Drc`: verified locally via `lceda-pro` (`tools/lceda_verify.py`).
  - Schematic-PCB parity, BOM coverage, high-speed skew drift, and Route A panel outline verification: **PASS**.
- **Online JLCPCB DFM Baseline (`DFMP2611090679`, `2026-11-09`)**: `0` PCB DFM hazards, `0` SMT DFM hazards/warnings, `21/21` BOM/CPL matched on `99.3 × 70.0 mm` panel (`SHA-256: 1e40f10802b66329e2c5d5bd2c594435227034f59d1e13a6fc8fb27385fb34bf`). Zero hazards does not imply zero PCB warnings or final order release.

## 2. Locked Manufacturing Decisions (Owner Approved)
- **Stackup & Impedance**: JLCPCB 4-layer `JLC04161H-3313` (1 oz outer / 0.5 oz inner), nominal `85 Ω` (`0.1575 mm` / `0.1524 mm`), free `+/-20%` impedance-control tier (never revert to "no requirement").
- **Gold Fingers (`J1`)**: Active x4 span only (`active x4 span only`), **ENIG soft gold** (`1 µin`), **no thickness bevel** (**first-article deviation accepted** by **project owner decision**; low insertion count, straight slow insertion, edge thickness `1.44–1.70 mm` screened per board).
- **x8-Only Dummy Area**: **dummy copper-free/unplated/insulation requirement PASS** (4-layer copper-free, no plating, verified by `tools/audit_j1_dummy_no_copper.py`).
- **Finished-Height Hard Limit**: **`38.5 mm`** (Route A top-edge panel only). Historical `38.2 mm` saw line and full-width **V-cut** are rejected: **V-cut `+/-0.4 mm` worst case reaches `38.4 mm`** with `0.6–1.0 mm` dome and cannot bridge M.2 edge cutouts (**structural verdict remains FAIL** for dual-edge/V-cut).

## 3. Assembly Routes (Route A Recommended vs. Route B Backup)
- **Route A (Recommended — JLCPCB SMT + Top-Edge Process Strip)**: **Route A remains BLOCKED** (`1/5` PASS in `docs/production/TOP_EDGE_PANEL_PLAN.md`; Item #5 PASS on `2026-12-12`). Unlocks only after Items #1–#5 are all PASS and archived.
- **Route B (Backup — Bare PCB + Manual Assembly)**: Retained as fallback (`docs/production/HAND_ASSEMBLY_MANUAL.md`). Requires local stencil, solder paste, reflow/hot-air capability, and pre-power inspection even when no JLCPCB stencil is ordered.
- **Inventory Policy**: Temporary LCSC stockouts do not trigger component substitution (owner directive `2026-12-12`); keep the locked 14 C-numbers.
