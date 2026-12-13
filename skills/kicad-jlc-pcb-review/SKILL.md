---
name: kicad-jlc-pcb-review
description: Audit and review KiCad PCB designs, schematics, BOM/CPL files, panelization geometry, and JLCPCB/LCSC manufacturing order parameters before fabrication. Use when the user asks to review, optimize, or preflight a KiCad board, check DFM/SMT readiness, verify high-speed differential pairs or buck power margins, prepare a JLCPCB panel/SMT order, or run pre-release checks.
---

# KiCad and JLCPCB PCB Pre-Release Review

A structured, evidence-first review workflow for KiCad PCB and schematic projects targeting JLCPCB PCB fabrication and SMT assembly.

## When to Use

- Reviewing a KiCad schematic or PCB before generating Gerber, Drill, BOM, or CPL files.
- Auditing power integrity, high-speed differential routing, or mechanical/connector geometry.
- Preparing or verifying a JLCPCB domestic/international PCB + SMT order draft (including custom panels and process rails).
- Checking whether documentation, audit scripts, and manufacturing files are synchronized without drift.

## Core Principles

1. **Evidence over intent**: Separate design intent (specs, budgets) from verified implementation (DRC/ERC, script outputs, online DFM screenshots). Never mark a gate PASS without verifiable evidence.
2. **Production layers are authoritative**: Anything the factory must cut, drill, plate, or leave bare must exist on manufacturing layers (`Edge.Cuts`, copper, `Mask`, `Paste`, `Drill`). Never rely on `F.Fab` notes or prose alone.
3. **Fail-closed on ambiguity**: When a tool, KiCad binary, or online preview is unavailable, report the exact skipped scope instead of assuming PASS.
4. **Dual-path verification for critical dimensions**: Verify sensitive mechanical coordinates (edge connectors, mounting holes, panel cut lines) via two independent paths (for example, datasheet datum vs. board outline geometry).

## Review Workflow

### Step 1: Baseline and Tooling Check

Check the repository state and available tools before making claims:

- Confirm clean working tree (`git status`) and identify authoritative design files (`*.kicad_sch`, `*.kicad_pcb`, mechanical DXF, BOM/CPL).
- Check whether `kicad-cli` and `pcbnew` are available in the current environment. If KiCad is absent, limit scope to static S-expression parsing, document/claim audits, and order-side checks; do not alter ERC/DRC PASS status.
- Run all registered repository audit scripts first and record executed vs. skipped counts.

### Step 2: Mechanical and Connector Audit

Verify physical fit and manufacturing geometry:

- Confirm footprint origin vs. datasheet mechanical datum (never mix pad-field center with locating-peg datum).
- For edge connectors (such as PCIe gold fingers), verify A/B side layer mapping, bevel inner-layer copper keepout, and dummy-region no-copper/no-mask-opening rules.
- For panelized boards or SMT process rails (such as boards under 70 x 70 mm), verify rail width, depaneling structure (mousebites/slots/V-cut), copper clearance from the cut line (including routing tolerance), tooling holes, and fiducials. Confirm no panel feature touches gold-finger mating edges.

### Step 3: Electrical, Power, and High-Speed Audit

Inspect the highest-risk electrical failure modes under worst-case conditions:

- **Power stage**: Compare inductor saturation current (`Isat`) against regulator maximum current limit, and peak inductor current (`ILpeak`) against minimum current limit. Check MLCC DC-bias derating, ripple current, and switch-node loop area.
- **Connector current sharing**: Check per-pin rated current on multi-pin power rails fed from a single bus; flag sensitivity to unknown contact resistance and define first-article thermal/voltage measurement criteria.
- **High-speed pairs**: Verify target impedance against the exact JLCPCB stackup (for example, `JLC04161H-3313` vs. `7628`) and copper weights (`1 oz` outer / `0.5 oz` inner). Check reference-plane continuity, return-via symmetry at layer transitions, and intra-pair skew.

### Step 4: BOM, CPL, and Online DFM/Order Preflight

Verify manufacturing outputs against the live JLCPCB order page:

- Confirm 1-to-1 parity across schematic, PCB, BOM, and CPL (designator, value, footprint, LCSC C-number, layer, rotation).
- Upload pure CAM archives (Gerber + separated PTH/NPTH drills + job file only; no CAD/docs/BOM) for online PCB/SMT DFM and archive task IDs, ZIP SHA-256 hashes, and top/bottom 2D screenshots.
- On the order page, explicitly verify and lock: layer count, board thickness, copper weights, stackup ID, impedance tolerance tier, surface finish, gold-finger bevel setting, L1-L4 layer order mapping, and manual CAM production-proof confirmation whenever custom panel features or remarks are required.
- For SMT orders, classify parts into Basic vs. Extended library, record feeder-change fees, and confirm pin-1 alignment and paste overlay on the CPL preview page (especially fine-pitch connectors, polarized LEDs, and exposed-pad ICs).

### Step 5: Staged Documentation and Release Gate

- Separate **first-article ordering blockers** from **post-arrival production-release tests** (edge thickness screening, full-load ripple/thermal tests, link training).
- Update tracking and production documents in staged commits, re-running audit scripts after each commit.
- Use `references/review-prompts.md` for targeted adversarial review prompts and recommended KiCad 10 plugins.

## Gotchas

- **Default order options silently override design intent**: Check impedance tier, stackup, bevel, and quality-compensation checkboxes every session; selecting SMT on JLCPCB automatically cancels a standalone steel stencil.
- **Unannounced factory rail edits**: If a customer panel lacks tooling holes or fiducials, JLCPCB may add or modify rails/marks without notice unless production-file confirmation is enabled or features are built directly into `Edge.Cuts`.
- **Stale rotation offsets**: KiCad footprint zero-degree orientation often differs from JLCPCB SMT library orientation; always verify pin-1 visually on the online SMT preview rather than trusting raw KiCad angles.
- **Zero hazards does not mean zero warnings**: Record remaining DFM warnings explicitly instead of collapsing a zero-hazard report into "clean".
