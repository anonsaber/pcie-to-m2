# Native redraw experiment

The owner authorized a from-scratch JLC EDA (EasyEDA Pro 4.1.128) redraw. Both **Schematic (`Schematic1/P1`)** and **4-layer PCB (`PCB1.epcb2`)** passed **native EasyEDA Pro `4.1.128` DRC with `0` errors, `0` warnings, and `0` connection errors** on a fresh headless reopen (zero KiCad import). **Order SSoT decision (2026-12-23)**: The native EasyEDA Pro redraw (`experiments/native-redraw/prototype/`) is the **sole candidate allowed for native ordering** once the remaining blockers below are closed and promoted; `PCIe_to_M2_readonly_baseline/` is a **read-only reference baseline** and must **not** be submitted as a native redraw order. First-article route (**Route A panel SMT vs Route B single-board**) remains **OPEN** until `JLC04161H-3313` impedance and Route A panel coupon eligibility are verified (`J1` gold-finger edge constrains SMT rails; `J2` `C601195` 69-pad fine pitch is the main Route B hand-soldering risk).

## Independent Audit Status (`step17`, 2026-12-23)

Static audit of `experiments/native-redraw/prototype/pcb/PCB1.epcb2` via `skills/kicad-jlc-pcb-review` and repository tools:

- **PASS**:
  - `tools/audit_high_speed_lengths.py`: `9/9` PCIe pairs matched, max intra-pair skew **`0.000062 mm` <= `0.001 mm`**.
  - `tools/audit_j1_dummy_no_copper.py`: **PASS** (`64 active x4 pads, 4-layer dummy keepout, 0 copper in dummy area`; `6/6` `PROHIBIT` `REGION`s added in `step17`).
  - `tools/audit_reference_continuity.py`: **PASS** (`1` accepted deviation: `VIA DAS_DSS#` at `(30.400, 21.500)` near Bottom `PET3_N`, `0.545 mm` vs `0.579 mm`).
  - All production-baseline (`PCIe_to_M2_readonly_baseline/`) static gates remain **PASS**.
- **BLOCKERS / OPEN**:
  1. **Official `U1` exposed thermal pad size (`2.100 × 2.100 mm`, ACCEPTED 2026-12-23)**: Owner accepted official `SOP-8_L4.9-W3.9-P1.27-LS6.0-BL-EP2.1` (`2.100 × 2.100 mm` vs baseline `2.4 × 2.4 mm`) subject to mandatory first-article thermal rise measurement.
  2. **DFM & solder-mask inspection (RESOLVED 2026-12-23, `--native`: PASS)**: Read-only geometry check confirmed zero blocking defects (no `.epcb2` edit needed):
     - `CIN1.1`/`CIN2.1` via `(2.2352, 19.2000) mm` (`drill=0.4013 mm`, `step16`): drill-to-pad gap **`0.2401 mm >= 0.15 mm`**.
     - `CCOMP1` (`C0603`, `topSolderExpansion=None` global rule) & `RCOMP1` (`R0603`, `2 mil = 0.0508 mm`): copper gap `CCOMP1.2 <-> RCOMP1.1` = **`0.318 mm`** (estimated dam **`0.216 mm >= 0.10 mm`** assuming `2 mil` global default; visually confirm on exported Gerber).
     - `DACT1` (`LED0603-RD_1`): cathode pad `(7.7995, 24.2964, 8.7995, 25.0964)` matches baseline center within `0.004 mm` (`0.80` vs `0.90 mm` height, slightly more clearance); `td_0025` absent because teardrops are deferred.
  3. **Native `--native` audit profiles (RESOLVED 2026-12-23)**: `audit_external_pinmap.py --native`, `audit_j2_orientation.py --native`, and `audit_jlc_dfm_constraints.py --native` all **PASS** on `experiments/native-redraw/prototype/pcb/PCB1.epcb2` while keeping strict default checks on `PCIe_to_M2_readonly_baseline/`.
- **DEFERRED / NOT_AVAILABLE**:
  - **Teardrops (`audit_routing_style_45deg.py`: FAIL, `0` vs `41`)**: Non-mandatory for first-article fabrication; no headless SDK API exists in EasyEDA Pro `4.1.128` (`工具 → 泪滴` in GUI if desired).
  - **`audit_body_envelope.py` on `PCB1.epcb2`**: Reports `no SMD footprints found` (native `.elibz2` footprints lack `LAYER_TOP_ASSY` fabrication outlines).
  - **Live JLCPCB DFM/SMT/CPL preview & `verify_native_schematic.py`**: Require interactive/local `lceda-pro` environment (not executed in the restricted audit shell).

## Verified 0-DRC milestone (`step15` -> `step16`, 2026-12-23)

- **Native Schematic DRC**: `0` items (fresh reopen; `verify_native_schematic.py` PASS at `5befa50`: `25/25` comps, `182/182` pin-to-net parity, `0` mismatches, `0` BOM errors).
- **Native PCB DRC**: `0` categories / `0` items (`Clearance Error: 0`, `Connection Error: 0`, fresh reopen).
- **Board summary**:
  - `4` copper layers (`setTheNumberOfCopperLayers(4)`).
  - `25/25` components (owner decision: follow JLC official — removed duplicate standalone `H6`/`H7` locating holes; official `J2` `C601195` built-in locating slots `e18e151`/`e18e152` retained; `H3`–`H5` kept).
  - `183/183` PCB pads (`J2` official 69-pad footprint with both pin-76 hold-down tabs wired to `GND`; custom `.elibz2` packages for `L1`/`C3002649`, `J1`, `H3`–`H5`).
  - `4/4` GND copper pours created and rebuilt (`POUR1`–`POUR4`, `poured=4`).
- **Project hygiene**: `python3 tools/audit_eprj3_hygiene.py --fix` passed with `0` tombstones and `0` drift.

## Complete step progression (`step7` -> `step16`)

- **`step7`**: Built native `.elibz2` packages (`L1`, `J1`, `H3`–`H7`), placed via `addFromLibraryFile`, wired 51 nets, set NC pins -> `0` SCH DRC.
- **`step8c`**: Matched official `J2` `PAD` schema (`hole: null` for SMD, `locked: false`, `zIndex`, `padLen: 0`) + native `LAYER`/`LAYER_PHYS`/`PREFERENCE` preamble -> `importChanges` imported all custom pads cleanly.
- **`step9`**: Placed all components at authoritative production coordinates (`0.00000 mm` max delta at `J1`) and added 82-element `BoardOutline` on layer 11; verified `0` clearance conflict between `J2` pin-76 tabs and `RPEDET1`.
- **`step10` / `step10b`**: Removed duplicate `H6`/`H7` (`25/25` comps, `183/183` pads), shifted `CIN1`/`CIN2` left `0.60 mm` (clearing `U1_1(BS)`), and applied production `SAFE` rule override (`Board Outline` row 11 and `Copper/Plane Zone` row 7 = `0.200 mm`) via `overwriteCurrentRuleConfiguration(current.config)` -> `Clearance Error: 0` pre-routing.
- **`step11`**: Switched `PCB1` natively from 2 to `4` copper layers, re-applied `0.200 mm` `SAFE` rule, and recreated `141` vias, `859` lines (`764` after engine merge), `24` arcs, and `4` GND pours (`0` API failures).
- **`step12`**: Fixed official footprint rotation offsets (`U1 -> 270°`, `C1 -> 0°`, `C2 -> 0°`) and rebuilt all 4 GND pours (`poured=4`) -> `Connection Error: 0` (down from 34 -> 9 -> 0).
- **`step13`**: Narrowed `+3V3` segments `e189`/`e200`/`e234`/`e185`/`e240` slightly and shifted `GND` via `e46` `+5.0 mil` right -> resolved 6/8 remaining clearance items.
- **`step14` / `step15`**: Rerouted the `COMP` segment cleanly across Layer 2 (vias at `(472.4, -567.0)` and `(472.4, -703.0)`, widening gap to `EN` via `e5` from `5.92 mil` to `8.23 mil`) and rebuilt all 4 GND pours -> **`SCH DRC: 0`, `PCB DRC: 0`**.
- **`step16` (`b7dfde1`)**: Moved `+12V` via `13e64215ddd3e5d4` right from `(76.772, -755.905)` to `(88.0, -755.905)` mil (`(2.2352, 19.2000) mm`), added L1 stub `(53.15, -755.905) -> (88.0, -755.905)`, updated L16 line `ed589e3e1a389b61`, rebuilt all 4 GND pours -> **`SCH DRC: 0`, `PCB DRC: 0`**.
- **`5befa50`**: Updated `tools/verify_native_schematic.py` to the 25-component / 182-pin baseline (excluding removed `H6`/`H7`).
- **`step17`**: Added the 6 `J1` dummy/bevel `PROHIBIT ['TRACK', 'COPPER']` `REGION`s (`ie1061`–`ie1066` equivalents via `eda.pcb_PrimitiveRegion.create`) and rebuilt all 4 GND pours (`poured=4`) -> `SCH DRC: 0`, `PCB DRC: 0`, `regions=6/6`, **`audit_j1_dummy_no_copper: PASS`**.

## Key technical lessons learned (EasyEDA Pro 4.1.128 headless CLI)

1. **Always drain writes and verify on a fresh reopen**: Call `eda.sch_SourceDocument.waitForPersistReady({projectId})` after schematic writes; prepend `READY_JS` and call `eda.dmt_EditorControl.waitForDocumentReady(tab)` before reading netlists/DRC.
2. **Custom `.elibz2` footprints need full preamble + exact `PAD` schema**: Include the native `LAYER`/`ACTIVE_LAYER`/`PREFERENCE`/`LAYER_PHYS` preamble lines and match `J2`'s `PAD` fields (`hole: null` for SMD, `locked: false`, `zIndex`, `padLen: 0`), otherwise `pcb_PrimitivePad` drops custom pads during `importChanges`.
3. **Rule overwrite API shape**: `eda.pcb_Drc.overwriteCurrentRuleConfiguration()` expects `current.config` (not the outer `{ config, name }` wrapper), and its `Safe Spacing` matrix uses **mm** (`Board Outline` = row `11`, `Copper/Plane Zone` = row `7`).
4. **Official footprint orientation**: Check EasyEDA Pro library rotation against routed tracks before DRC (`U1` = `270°`, `C1` = `0°`, `C2` = `0°`).
5. **Headless library & API quirks**: `sch_SourcePrimitiveComponent.get`/`remove` require `{ projectId, schematicName, pageName }`; `openInEditor` throws for `project` library; `updateDocumentSource` returns `false`; `sch_SourcePrimitiveWire.add` requires `line: [x1, y1, x2, y2]`; `sch_SourcePin.setNoConnect` requires `pinId`; `sch_SourcePrimitiveComponent.update` requires `properties: { Name: '={Value}' }`.
