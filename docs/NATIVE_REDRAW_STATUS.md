# Native redraw status (`PCIe_to_M2_native/`)

The owner authorized a from-scratch JLC EDA (EasyEDA Pro 4.1.128) redraw. Both **Schematic (`Schematic1/P1`)** and **4-layer PCB (`PCB1.epcb2`)** passed **native EasyEDA Pro `4.1.128` DRC with `0` errors, `0` warnings, and `0` connection errors** on a fresh headless reopen (zero KiCad import). **SSoT decision (2026-12-23, PR #26)**: `PCIe_to_M2_native/` is the sole active SSoT and default target for all `tools/*.py` scripts and CI gates; the historical KiCad-migrated baseline has been archived to `unsupport-legacy/PCIe_to_M2_readonly_baseline/` (unmaintained, excluded from CI).

## Independent Audit Status (2026-12-23, Native-Default CI)

All 19 active CI gates target `PCIe_to_M2_native/` by default (with explicit `--allow-*` flags for every authorized design exception; `--native` removed in PR #26):

- **PASS**:
  - `tools/audit_native_official_lib.py --allow-u1-official-ep-2p1mm --allow-custom-footprints=L1,J1,H3,H4,H5 --allow-h4-h5-npth-zero-ring --allow-j2-layer12-locating-cutouts`: **PASS** (`20/20` official footprints, `5/5` custom native footprints, `J2` Layer-12 cutouts `Ø1.10/Ø1.60 mm`, `U1` `2.100 × 2.100 mm` EP + 4 external GND vias, `0` pad-net drift).
  - `tools/audit_body_envelope.py`: **PASS** (`21/21` SMD footprints verified via `Top Assembly` / `L48` / `Courtyard`, `0` overlaps, `0` tight clearances).
  - `tools/audit_high_speed_lengths.py` & `tools/audit_document_drift.py`: **PASS** (`9/9` PCIe pairs matched, max intra-pair skew **`0.000062 mm` <= `0.001 mm`**).
  - `tools/audit_j1_dummy_no_copper.py --allow-x8-dummy-x4-elec`: **PASS** (`64` active x4 pads, 4-layer dummy keepout, `0` copper in dummy area; `6/6` `PROHIBIT` `REGION`s).
  - `tools/audit_reference_continuity.py`: **PASS** (`1` accepted deviation: `VIA DAS_DSS#` at `(30.400, 21.500)` near Bottom `PET3_N`, `0.545 mm` vs `0.579 mm`).
  - `tools/audit_external_pinmap.py --allow-j2-pin76-gnd`: **PASS**.
  - `tools/audit_j2_orientation.py --allow-j2-builtin-locating-slots`: **PASS**.
  - `tools/audit_routing_style_45deg.py --allow-no-teardrops`: **PASS** (`583` target-net segments, `0` non-45° segments; `0` teardrops explicitly authorized per owner decision).
  - `tools/audit_bom_cpl_drift.py` & `tools/audit_documented_bom.py`: **PASS** (`bom/jlc_preview_native/`, `21/21` SMD refs, `14/14` LCSC C-numbers, hashes fresh).
  - `tools/audit_eprj3_hygiene.py --allow-native-lceda-raw-format`: **PASS** (`--fix` prohibited on default native project to preserve 100% `lceda-pro` provenance).
  - `tools/audit_jlc_dfm_constraints.py --allow-j2-dual-pin76-tabs --allow-official-soldermask-rules`: **PASS** (`CIN1.1`/`CIN2.1` via drill-to-pad gap `0.2401 mm >= 0.15 mm`; `CCOMP1.2 <-> RCOMP1.1` solder-mask dam `0.216 mm >= 0.10 mm`; `DACT1` cathode clearance verified).
- **Local `lceda-pro` verification**:
  - Run `python3 tools/lceda_verify.py --check-drills` locally for headless SCH/PCB DRC and Gerber/Excellon drill verification.

## Verified 0-DRC milestone (`step15` -> `step16`, 2026-12-23)

- **Native Schematic DRC**: `0` items (fresh reopen; `verify_native_schematic.py` PASS at `5befa50`: `25/25` comps, `182/182` pin-to-net parity, `0` mismatches, `0` BOM errors).
- **Native PCB DRC**: `0` categories / `0` items (`Clearance Error: 0`, `Connection Error: 0`, fresh reopen).
- **Board summary**:
  - `4` copper layers (`setTheNumberOfCopperLayers(4)`).
  - `25/25` components (owner decision: follow JLC official — removed duplicate standalone `H6`/`H7` locating holes; official `J2` `C601195` built-in locating slots `e18e151`/`e18e152` retained; `H3`–`H5` kept).
  - `183/183` PCB pads (`J2` official 69-pad footprint with both pin-76 hold-down tabs wired to `GND`; custom `.elibz2` packages for `L1`/`C3002649`, `J1`, `H3`–`H5`).
  - `4/4` GND copper pours created and rebuilt (`POUR1`–`POUR4`, `poured=4`).
- **Project hygiene**: `python3 tools/audit_eprj3_hygiene.py --allow-native-lceda-raw-format` passed.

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
