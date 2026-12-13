# AGENTS.md — PCIe-to-M.2 Project Instructions

Authoritative language: **English** for all repo docs/comments (except frozen `announce/*`). Cold archive baseline for removed historical logs: git commit `b7e80c6`.

## 1. Intent Confirmation Rule (Chinese User Protocol)
When the user (typically writing in Chinese) requests changes involving non-obvious architectural, hardware, DFM, or workflow trade-offs—or when requirements are ambiguous—restate the concrete plan concisely in **Chinese** and wait for confirmation before editing files.

## 2. Hard Guardrails
- **Never fake green**: Never relax thresholds, extend timeouts, add blind retries, or suppress checks to force a pass. Report missing prerequisites explicitly as `NOT_AVAILABLE` / `SKIPPED`.
- **No KiCad ERC/DRC claims without KiCad 10**: Local non-KiCad audits never substitute for native KiCad 10.0.6 ERC/DRC (`kicad/kicad:10.0.6-full` in GitHub Actions).
- **Never touch `announce/*`**: Protected by SHA-256 baseline (`tools/announce_baseline.json`) and 2-human-approval policy.
- **No `file:line` anchors**: Reference code via `path::symbol` only; never hardcode line numbers in Markdown.
- **No archive or mirror copies**: Never create archive directories or translated mirror docs; rely on git history (`b7e80c6`) as the cold archive.
- **No blind zone-crossing edits**: Never move signal vias/footprints across pre-filled `In1.Cu`/`In2.Cu` zones via script without KiCad zone refill.
- **No real orders/payments**: Never submit or pay JLCPCB orders without explicit user approval. Temporary part stockouts do not trigger part substitution; never reintroduce removed capacitor `CP`.
- **Branch discipline**: Never push directly to `main`; commit on a feature branch and run applicable audits before pushing.

## 3. On-Demand Documentation Routing (Do NOT Preload All Docs)
Load only the file matching your current task:

| Task | Read Only |
| --- | --- |
| Known traps, rejected designs, anti-priors | `docs/NEGATIVE_RESULTS.md` |
| Active blockers, pre-order & post-FAB gates | `docs/OPEN_GAPS.md` |
| Electrical/mechanical spec & P/N skew targets | `docs/design/DESIGN.md` |
| Manufacturing policy, Route A vs B, stackup | `docs/production/PRODUCTION.md` |
| BOM, LCSC C-numbers, Buck power parts | `docs/production/BOM.md` & `docs/production/JLC_CN_EVIDENCE.md` |
| Route A top-edge panel geometry & 5-item gate | `docs/production/TOP_EDGE_PANEL_PLAN.md` |
| JLCPCB order settings & layer mapping | `docs/production/JLC_ORDER_CHECKLIST.md` |
| Controlled impedance spec (`JLC04161H-3313`) | `docs/production/IMPEDANCE_REQUIREMENTS.md` |
| Route B manual soldering instructions | `docs/production/HAND_ASSEMBLY_MANUAL.md` |
| External standards & datasheet matrix | `docs/REFERENCE_MATRIX.md` |
| Pre-release review workflow & prompts | `skills/kicad-jlc-pcb-review/SKILL.md` |

## 4. Mandatory Verification Commands
- **Always (zero KiCad dependency)**:
  - `python3 tools/check_docs_and_invariants.py`
  - `python3 tools/audit_announce_invariants.py`
  - `python3 tools/audit_announce_modification.py`
  - `python3 tools/audit_manufacturing_claims.py`
- **KiCad 10 CI (`.github/workflows/repo-gates-kicad10.yml` & `kicad-review.yml`)**:
  - `audit_document_drift.py`, `audit_documented_bom.py`, `verify_schematic_pcb_parity.py`, `verify_export_ready.py`, `generate_panel.py`, `package_gerber_preview.py --panel`.
