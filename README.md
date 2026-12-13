# PCIe-to-M.2 Adapter (`PCIe_to_M2`)

4-layer PCIe Gen3 x4 (x8 mechanical / x4 electrical edge) to M.2 M-Key 2280 adapter designed in **KiCad 10.0** for **JLCPCB** (`JLC04161H-3313`).

## Key Specifications

| Parameter | Locked Value |
| --- | --- |
| Dimensions | `99.3 × 38.0 × 1.6 mm` (Route A finished height hard limit `38.5 mm`) |
| Stackup | 4-layer FR-4, `JLC04161H-3313` (1 oz outer / 0.5 oz inner) |
| Impedance | Nominal `85 Ω` diff pairs (`0.1575 mm` width / `0.1524 mm` gap), JLCPCB free `+/-20%` tier |
| Surface Finish | ENIG `1 µin` soft gold, no thickness bevel (first-article accepted deviation) |
| Power | `12 V` PCIe input → `RT8296AHZSP` (`C259730`) synchronous buck → `3.3 V / 3 A` (`L1 = 6.8 µH`, `C3002649`) |
| Assembly BOM | 21 Top-side SMD designators, 14 unique LCSC C-numbers (7 Basic + 7 Extended) |
| Scope Exclusions | No USB, Bluetooth sideband, SMBus, redriver/retimer, Gen4, or Gen5 |

## Authoritative Sources & CI

- **Design files**: `PCIe_to_M2.kicad_sch`, `PCIe_to_M2.kicad_pcb`, `PCIe_to_M2.kicad_pro`, `fp-lib-table`, `libraries/`, `SPEC-PCIE-to-M.2.dxf`.
- **Automated KiCad 10 CI**:
  - `.github/workflows/kicad-review.yml` + `kicad-review.toml`: native KiCad `10.0.6` ERC/DRC/parity/BOM/release checks + offline interactive HTML diff report (`ERC 0/0`, `DRC 0 err / 4 baseline warn`, `Parity 0/0`).
  - `.github/workflows/repo-gates-kicad10.yml`: non-KiCad hygiene/invariant checks, KiCad 10 repo gates, Route A top-edge panel generation (`tools/generate_panel.py`), and JLCPCB upload ZIP packaging (`tools/package_gerber_preview.py --panel`).
- **Cold archive**: Removed historical audit/session logs are preserved in git history at commit `b7e80c6`.

## Directory Map

| Path | Role |
| --- | --- |
| `AGENTS.md` | Agent entry rules, on-demand doc routing, hard guardrails |
| `docs/` | Engineering specs, production policies, anti-priors, and active gaps (see `docs/README.md`) |
| `tools/` | KiCad 10 audit, BOM/CPL, panel build, packaging, and repo-hygiene scripts |
| `libraries/` | Local `Custom.pretty` and `Production.pretty` KiCad footprints |
| `bom/` | Generated JLCPCB BOM/CPL snapshots (`bom/jlc_preview_current/`) |
| `skills/` | Reusable `kicad-jlc-pcb-review` AI review skill |
| `announce/` | Frozen public statement package (protected by SHA-256 baseline) |
| `datasheets/` | Vendor datasheets and mechanical drawings |
