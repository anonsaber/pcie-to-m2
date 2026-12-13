# Documentation Index

Single index for all active documentation under `docs/`. Historical logs and closed forensics were retired at git commit `b7e80c6` (no archive directory is maintained).

## Core Reference & Tracking

| File | Purpose |
| --- | --- |
| `NEGATIVE_RESULTS.md` | Anti-prior lookup table of rejected designs, hardware/DFM traps, and replacements |
| `OPEN_GAPS.md` | Active-only pre-order blockers, optional KiCad micro-tweaks, and post-FAB release gates |
| `REFERENCE_MATRIX.md` | External standards, datasheets, and vendor source matrix |

## Design (`docs/design/`)

| File | Purpose |
| --- | --- |
| `design/DESIGN.md` | Electrical/mechanical specs, pin mapping, locked P/N skews, power budget, bring-up tests |

## Production (`docs/production/`)

| File | Purpose |
| --- | --- |
| `production/PRODUCTION.md` | Manufacturing policy, Route A vs B, stackup/finish decisions, readiness status |
| `production/BOM.md` | Authoritative 21-ref assembly BOM, Buck passives, and LCSC C-number mapping |
| `production/JLC_CN_EVIDENCE.md` | JLCPCB domestic catalog verification table (14 C-numbers paired with URLs & MPNs) |
| `production/TOP_EDGE_PANEL_PLAN.md` | Route A `99.3 × 70.0 mm` top-edge panel geometry and 5-item PASS gate |
| `production/JLC_ORDER_CHECKLIST.md` | JLCPCB order parameters, layer mapping, and pre-order verification steps |
| `production/IMPEDANCE_REQUIREMENTS.md` | `JLC04161H-3313` 85 Ω differential impedance specification |
| `production/HAND_ASSEMBLY_MANUAL.md` | Route B manual soldering instructions and first power-up checklist |

## Assets (`docs/assets/`)

- `assets/assembly/`: Manual assembly placement SVGs
- `assets/dfm/`: Archived JLCPCB DFM/SMT preview screenshots
- `assets/mechanical/`: 2280 adapter mechanical drawings
