# AGENTS.md — PCIe-to-M.2 Project Instructions

Authoritative language: **English** for all repo docs/comments (except frozen `announce/*`). Cold archive baseline for KiCad 10: tag `archive/kicad-10-baseline` (`4f728a4`); historical logs: `b7e80c6`.

## 1. Intent Confirmation Rule (Chinese User Protocol)
For non-obvious architectural, hardware, DFM, or workflow trade-offs—or ambiguous requests—restate the plan concisely in **Chinese** and wait for confirmation before editing.

## 2. Hard Guardrails
- **100% `lceda-pro` CLI/GUI only**: All edits, pour rebuilds, DRC, and exports on `.eprj3`/`.esch2`/`.epcb2` MUST use `lceda-pro` CLI/GUI; never edit raw design files directly (Python audits are read-only; exception: `audit_eprj3_hygiene.py --fix` EOF `\n`).
- **Never fake green**: Never relax thresholds, extend timeouts, add blind retries, or suppress checks. Report missing prerequisites as `NOT_AVAILABLE`/`SKIPPED`.
- **Explicit audit exception flags**: Every non-standard design choice or waiver in `tools/audit_*.py` MUST require an explicit `--allow-*` CLI flag (never implicitly accepted by default), echo active flags on PASS, and appear visibly in CI.
- **Order SSoT**: `PCIe_to_M2_native/` is the sole native order candidate (after closing blockers); `PCIe_to_M2_readonly_baseline/` is read-only ref only.
- **Headless session & persistence barriers**: Always close `lceda-pro open --headless true` via `session close --session <id> --destroy` (`try/finally`/`trap`). Wait for `DMT_Project.waitForReady` + `SCH_Document.waitForAllDocsConsistent` before netlist/DRC.
- **No blind zone-crossing edits**: Never move vias/footprints across pre-filled `In1.Cu`/`In2.Cu` zones without `pcb_PrimitivePour.rebuildAllCopperRegions`; panel mode must NOT refill zones.
- **No real orders/payments or unapproved BOM swaps**: Never submit/pay JLCPCB orders without approval. Stockouts never trigger swaps; removed `CP` is banned.
- **Branch discipline**: Never push to `main`; use feature branches and run all static + local `lceda-pro` gates before PRs (`announce/*` SHA-256 lock and doc hygiene enforced by `check_docs_and_invariants.py` and `audit_announce_*.py`).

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
| Route A DFM regression checks, preview ZIP & review | `docs/production/DFM_REVIEW.md` |
| JLCPCB order settings & layer mapping | `docs/production/JLC_ORDER_CHECKLIST.md` |
| Controlled impedance spec (`JLC04161H-3313`) | `docs/production/IMPEDANCE_REQUIREMENTS.md` |
| Route B manual soldering instructions | `docs/production/HAND_ASSEMBLY_MANUAL.md` |
| External standards & datasheet matrix | `docs/REFERENCE_MATRIX.md` |

## 4. Mandatory Verification Commands
- **Always (zero-EDA CI & local)**:
  - `python3 tools/check_docs_and_invariants.py`
  - `python3 tools/audit_announce_invariants.py`
  - `python3 tools/audit_announce_modification.py`
  - `python3 tools/audit_manufacturing_claims.py`
  - `python3 tools/verify_2280_adapter_sync.py`
  - `python3 tools/audit_body_envelope.py`
  - `python3 tools/audit_j1_dummy_no_copper.py --allow-x8-dummy-x4-elec`
  - `python3 tools/audit_eprj3_hygiene.py` (`--fix` after `lceda-pro` saves)
  - `python3 tools/generate_panel.py`
- **Local `lceda-pro` headless + JLCPCB browser**:
  - `python3 tools/lceda_verify.py` (SCH/PCB DRC; `--native --check-drills` for native + drill audit)
  - JLCPCB online DFM/SMT preview via browser before order submission.
