# PCIe-to-M.2 Adapter

4-layer PCIe Gen3 x4 (x8 mechanical / x4 electrical edge) to M.2 M-Key 2280 adapter designed in **EasyEDA Pro (`.eprj3`)** for **JLCPCB** (`JLC04161H-3313`).

## Key Specifications

| Parameter | Locked Value |
| --- | --- |
| Dimensions | `99.300 × 38.250 × 1.6 mm` (Route A top-edge panel `99.300 × 70.250 mm`; finished height hard limit `38.5 mm`) |
| Stackup | 4-layer FR-4, `JLC04161H-3313` (1 oz outer / 0.5 oz inner) |
| Impedance | Nominal `85 Ω` diff pairs (`0.1575 mm` width / `0.1524 mm` gap), JLCPCB free `+/-20%` tier |
| Surface Finish | ENIG `1 µin` soft gold, no thickness bevel (first-article accepted deviation) |
| Power | `12 V` PCIe input → `RT8296AHZSP` (`C259730`) synchronous buck → `3.3 V / 3 A` (`L1 = 6.8 µH`, `C3002649`) |
| Assembly BOM | 21 Top-side SMD designators, 14 unique LCSC C-numbers (7 Basic + 7 Extended) |
| Scope Exclusions | No USB, Bluetooth sideband, SMBus, redriver/retimer, Gen4, or Gen5 |

## Authoritative Sources & Verification

- **Order SSoT (Native Redraw)**: `PCIe_to_M2_native/` (`sch/`, `pcb/`, `.eprj3`; 100% native EasyEDA Pro `4.1.128` redraw) — sole candidate allowed for native ordering. Route A vs Route B remains **OPEN** pending JLCPCB coupon verification for `JLC04161H-3313` impedance and Route A panel.
- **Read-Only Reference Baseline**: `PCIe_to_M2_readonly_baseline/` (`PCIe_to_M2.eprj3`, `sch/`, `pcb/`, `panel/`, migrated from KiCad `10.0.6`) and `SPEC-PCIE-to-M.2.dxf` — reference and legacy static-check baseline only; **prohibited for native ordering**.
- **Automated CI (`.github/workflows/repo-gates-eprj3.yml`)**: runs zero-EDA Python invariant/doc/`announce/*` audits, body-envelope & `J1` dummy-no-copper checks, and Route A panel build (`tools/generate_panel.py`).
- **Local `lceda-pro` + Browser Verification**: native SCH/PCB DRC and manufacturing exports run locally via `python3 tools/lceda_verify.py` (`lceda-pro >= 4.1.128` + `Xvfb`); JLCPCB DFM/SMT verification runs via JLCPCB browser preview. Official EasyEDA CLI/format skills are published at [easyeda/skills](https://github.com/orgs/easyeda/repositories?q=skill).
- **Archives**: Final KiCad 10 baseline is tagged at `archive/kicad-10-baseline` (`4f728a4`); historical logs live at `b7e80c6`.

## Directory Map

| Path | Role |
| --- | --- |
| `AGENTS.md` | Agent entry rules, on-demand doc routing, hard guardrails |
| `PCIe_to_M2_native/` | Native EasyEDA Pro `4.1.128` redraw — sole candidate allowed for native ordering (see `docs/NATIVE_REDRAW_STATUS.md`) |
| `PCIe_to_M2_readonly_baseline/` | Read-only migrated reference baseline (KiCad 10 origin; prohibited for native ordering) |
| `docs/` | Engineering specs, production policies, anti-priors, and active gaps (see `docs/README.md`) |
| `tools/` | `.eprj3` parser, invariant audits, Route A panel build, and `lceda_verify.py` |
| `bom/` | Generated JLCPCB BOM/CPL snapshots (`bom/jlc_preview_current/`) |
| `announce/` | Frozen public statement package (protected by SHA-256 baseline) |
| `datasheets/` | Vendor datasheets and mechanical drawings |
