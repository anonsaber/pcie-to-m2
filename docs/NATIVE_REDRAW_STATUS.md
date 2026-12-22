# Native redraw experiment

The owner authorized a from-scratch JLC EDA (EasyEDA Pro 4.1.128) redraw. This is an unfinished experiment (**schematic complete at 0 DRC, PCB synced/placed/4-layer routed with 4 known issues remaining**) and is **not** an orderable design. The existing production project under `PCIe_to_M2/` remains authoritative.

## Verified schematic milestone (2026-12-23, 25 components)

The isolated prototype in `experiments/native-redraw/prototype/` holds a **100% native EasyEDA Pro 4.1.128 single-board schematic** (`Schematic1` / `P1` + `PCB1`; unused `Schematic2` and `PCB1_1` removed, zero KiCad import):

- **Components in native netlist**: `25/25`
  - 19 BOM parts from the official EasyEDA Pro system library (relocated inside the A4 sheet frame; `REN1` fixed to `Name='={Value}'`).
  - `J2` (`C601195`, official 69-pad footprint `CONN-SMD_91302-32-067RDM`): 67 signal pads plus 2 symmetric SMD hold-down tabs numbered `76` wired to `GND`; all 21 unconnected pins flagged No-Connect via `sch_SourcePin.setNoConnect`.
  - **Duplicate locating holes removed (owner decision: follow JLC official)**: Standalone `H6` (1.10 mm) and `H7` (1.60 mm) were removed from `Schematic1` and synced out of `PCB1`, because official `J2` (`C601195`) already provides built-in locating slots (`e18e151`, `e18e152`) at those exact positions. `H3`, `H4`, and `H5` remain.
  - `L1` (`C3002649` / `CKST0605-6.8uH/M`), `J1` (64-pin PCIe x8 mechanical / x4 active edge connector), and `H3`–`H5` (mounting holes): built as **100% native EasyEDA Pro 4.1.128 `.elibz2` packages** matching verified production pad geometries, placed via `sch_SourcePrimitiveComponent.addFromLibraryFile`.
- **Native schematic DRC**: `0` errors, `0` warnings (fresh reopen).
- **Project hygiene**: `python3 tools/audit_eprj3_hygiene.py --fix` passed with `0` tombstones and `0` drift.

## In-progress PCB milestone (`step8c` -> `step11`, 2026-12-23)

- **PCB sync & pad schema (`step8c`)**: Matched official `J2` 4.1.128 `PAD` schema (`hole: null` for SMD, `locked: false`, `zIndex`, `padLen: 0`) plus native `LAYER`/`LAYER_PHYS`/`PREFERENCE` preamble in `.elibz2` footprints so all custom footprint pads import properly.
- **Placement & BoardOutline (`step9`, `step10`, `step10b`)**:
  - Synced `25/25` components and `183/183` pads (`H6`/`H7` removed cleanly).
  - Placed components at production coordinates (`0.00000 mm` max delta at `J1`).
  - Shifted `CIN1` and `CIN2` left by `0.60 mm` (`x: 133.8583 -> 110.2362 mil`) to resolve the `CIN1_2 (GND) <-> U1_1 (BS)` SMD pad overlap.
  - Verified zero clearance error between official `J2` pin-76 hold-down tabs (`x=22.349 mm, y=-3.650/-24.351 mm`) and `RPEDET1`.
  - Applied `SAFE` rule override (`copperThickness1oz`, `Board Outline` row 11 and `Copper/Plane Zone` row 7 set to `0.200 mm`) via `eda.pcb_Drc.overwriteCurrentRuleConfiguration(current.config)` -> reached **`Clearance Error: 0`** before routing (`Connection Error: 34` unrouted).
- **4-layer stackup & native routing import (`step11`)**:
  - Switched `PCB1` natively from 2 to **4 copper layers** (`eda.pcb_Layer.setTheNumberOfCopperLayers(4)`), re-applied the `0.200 mm` `SAFE` rule.
  - Recreated natively with `0` API failures: `141/141` vias, `859/859` lines (normalized by engine to `764` on reopen), `24/24` arcs, and `4/4` GND pours (`POUR1`–`POUR4` on layers 1, 2, 15, 16; `CIN1`/`CIN2` stubs `ie241/ie276/ie442/ie449` shifted `-23.6221 mil`).
  - Fresh reopen counts: `layers=4`, `comps=25/25`, `pads=183/183`, `lines=764`, `arcs=24`, `vias=145`, `pours=4`.
  - Current native PCB DRC (`step11`):
    - `Clearance Error`: 5 subcategories — `SMD Pad to Track (15)`, `Track to Via (1)`, `SMD Pad to Via (6)`, `Hole to SMD Pad (5)`, `Slot Region to Track (2)`.
    - `Connection Error`: 9 nets — `GND (113)`, `BS (2)`, `FB (2)`, `COMP (2)`, `EN (2)`, `SS (2)`, `+3V3 (4)`, `SW (2)`, `+12V (2)` (down from 34 unrouted nets).

## Known remaining items (next: `step12`)

1. **`U1` official footprint orientation / pad offset**: All 7 disconnected signal nets (`BS/FB/COMP/EN/SS/SW/+12V`) and the bulk of `SMD Pad to Track` / `SMD Pad to Via` / `Hole to SMD Pad` errors cluster at `U1_1..U1_8` (likely a rotation or origin mismatch between the official library `U1` footprint and production `PCIe_to_M2.epcb2`).
2. **`GND` copper pours not yet rebuilt**: `POUR1`–`POUR4` outlines exist, but `POURED` fill geometry has not been triggered yet, leaving `GND (113)` disconnected.
3. **`Slot Region to Track (2)`**: `+3V3` segments `e185` (`9.8 mil`) and `e240` (`10.6 mil`) vs official `J2` built-in slots `e18e151`/`e18e152` (default rule `>= 11.8 mil`).
4. **`Track to Via (1)`**: `+3V3: e234 <-> +12V: e100` (`5.9 mil` vs default `>= 6.0 mil`).

## Key technical lessons learned (EasyEDA Pro 4.1.128 headless CLI)

1. **Always drain writes and verify on a fresh reopen**: Call `eda.sch_SourceDocument.waitForPersistReady({projectId})` after schematic writes; prepend `READY_JS` and call `eda.dmt_EditorControl.waitForDocumentReady(tab)` before reading netlists/DRC.
2. **Custom `.elibz2` footprints need full preamble + exact `PAD` schema**: Include the native `LAYER`/`ACTIVE_LAYER`/`PREFERENCE`/`LAYER_PHYS` preamble lines and match `J2`'s `PAD` fields (`hole: null` for SMD, `locked: false`, `zIndex`, `padLen: 0`), otherwise `pcb_PrimitivePad` drops custom pads during `importChanges`.
3. **Rule overwrite API shape**: `eda.pcb_Drc.overwriteCurrentRuleConfiguration()` expects `current.config` (not the outer `{ config, name }` wrapper), and its `Safe Spacing` matrix uses **mm** (`Board Outline` = row `11`, `Copper/Plane Zone` = row `7`).
4. **Schematic remove API context**: `sch_SourcePrimitiveComponent.get` / `remove` require `{ projectId, schematicName, pageName }`.
5. **Headless library & API quirks**: `openInEditor` throws for `project` library in headless mode; `updateDocumentSource` returns `false`; `sch_SourcePrimitiveWire.add` requires `line: [x1, y1, x2, y2]`; `sch_SourcePin.setNoConnect` requires `pinId`; `sch_SourcePrimitiveComponent.update` requires `properties: { Name: '={Value}' }`.
