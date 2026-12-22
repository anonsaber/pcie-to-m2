# Native redraw experiment

The owner authorized a from-scratch JLC EDA (EasyEDA Pro 4.1.128) redraw. Both **Schematic (`Schematic1/P1`)** and **4-layer PCB (`PCB1.epcb2`)** now pass **native EasyEDA Pro `4.1.128` DRC with `0` errors, `0` warnings, and `0` connection errors** on a fresh headless reopen (zero KiCad import). The existing production project under `PCIe_to_M2/` remains authoritative until repo-level fabrication/DFM audits and physical review are completed; this does **not** guarantee JLCPCB free-coupon eligibility (unpublished server-side checks apply, and published exclusions cover panelized boards and controlled impedance).

## Verified 0-DRC milestone (`step15`, 2026-12-23)

- **Native Schematic DRC**: `0` items (fresh reopen).
- **Native PCB DRC**: `0` categories / `0` items (`Clearance Error: 0`, `Connection Error: 0`, fresh reopen).
- **Board summary**:
  - `4` copper layers (`setTheNumberOfCopperLayers(4)`).
  - `25/25` components (owner decision: follow JLC official — removed duplicate standalone `H6`/`H7` locating holes; official `J2` `C601195` built-in locating slots `e18e151`/`e18e152` retained; `H3`–`H5` kept).
  - `183/183` PCB pads (`J2` official 69-pad footprint with both pin-76 hold-down tabs wired to `GND`; custom `.elibz2` packages for `L1`/`C3002649`, `J1`, `H3`–`H5`).
  - `4/4` GND copper pours created and rebuilt (`POUR1`–`POUR4`, `poured=4`).
- **Project hygiene**: `python3 tools/audit_eprj3_hygiene.py --fix` passed with `0` tombstones and `0` drift.

## Complete step progression (`step7` -> `step15`)

- **`step7`**: Built native `.elibz2` packages (`L1`, `J1`, `H3`–`H7`), placed via `addFromLibraryFile`, wired 51 nets, set NC pins -> `0` SCH DRC.
- **`step8c`**: Matched official `J2` `PAD` schema (`hole: null` for SMD, `locked: false`, `zIndex`, `padLen: 0`) + native `LAYER`/`LAYER_PHYS`/`PREFERENCE` preamble -> `importChanges` imported all custom pads cleanly.
- **`step9`**: Placed all components at authoritative production coordinates (`0.00000 mm` max delta at `J1`) and added 82-element `BoardOutline` on layer 11; verified `0` clearance conflict between `J2` pin-76 tabs and `RPEDET1`.
- **`step10` / `step10b`**: Removed duplicate `H6`/`H7` (`25/25` comps, `183/183` pads), shifted `CIN1`/`CIN2` left `0.60 mm` (clearing `U1_1(BS)`), and applied production `SAFE` rule override (`Board Outline` row 11 and `Copper/Plane Zone` row 7 = `0.200 mm`) via `overwriteCurrentRuleConfiguration(current.config)` -> `Clearance Error: 0` pre-routing.
- **`step11`**: Switched `PCB1` natively from 2 to `4` copper layers, re-applied `0.200 mm` `SAFE` rule, and recreated `141` vias, `859` lines (`764` after engine merge), `24` arcs, and `4` GND pours (`0` API failures).
- **`step12`**: Fixed official footprint rotation offsets (`U1 -> 270°`, `C1 -> 0°`, `C2 -> 0°`) and rebuilt all 4 GND pours (`poured=4`) -> `Connection Error: 0` (down from 34 -> 9 -> 0).
- **`step13`**: Narrowed `+3V3` segments `e189`/`e200`/`e234`/`e185`/`e240` slightly and shifted `GND` via `e46` `+5.0 mil` right -> resolved 6/8 remaining clearance items.
- **`step14` / `step15`**: Rerouted the `COMP` segment cleanly across Layer 2 (vias at `(472.4, -567.0)` and `(472.4, -703.0)`, widening gap to `EN` via `e5` from `5.92 mil` to `8.23 mil`) and rebuilt all 4 GND pours -> **`SCH DRC: 0`, `PCB DRC: 0`**.

## Key technical lessons learned (EasyEDA Pro 4.1.128 headless CLI)

1. **Always drain writes and verify on a fresh reopen**: Call `eda.sch_SourceDocument.waitForPersistReady({projectId})` after schematic writes; prepend `READY_JS` and call `eda.dmt_EditorControl.waitForDocumentReady(tab)` before reading netlists/DRC.
2. **Custom `.elibz2` footprints need full preamble + exact `PAD` schema**: Include the native `LAYER`/`ACTIVE_LAYER`/`PREFERENCE`/`LAYER_PHYS` preamble lines and match `J2`'s `PAD` fields (`hole: null` for SMD, `locked: false`, `zIndex`, `padLen: 0`), otherwise `pcb_PrimitivePad` drops custom pads during `importChanges`.
3. **Rule overwrite API shape**: `eda.pcb_Drc.overwriteCurrentRuleConfiguration()` expects `current.config` (not the outer `{ config, name }` wrapper), and its `Safe Spacing` matrix uses **mm** (`Board Outline` = row `11`, `Copper/Plane Zone` = row `7`).
4. **Official footprint orientation**: Check EasyEDA Pro library rotation against routed tracks before DRC (`U1` = `270°`, `C1` = `0°`, `C2` = `0°`).
5. **Headless library & API quirks**: `sch_SourcePrimitiveComponent.get`/`remove` require `{ projectId, schematicName, pageName }`; `openInEditor` throws for `project` library; `updateDocumentSource` returns `false`; `sch_SourcePrimitiveWire.add` requires `line: [x1, y1, x2, y2]`; `sch_SourcePin.setNoConnect` requires `pinId`; `sch_SourcePrimitiveComponent.update` requires `properties: { Name: '={Value}' }`.
