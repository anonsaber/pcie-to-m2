# Native redraw experiment

The owner authorized a from-scratch JLC EDA (EasyEDA Pro 4.1.128) redraw. This is an unfinished experiment (schematic complete, PCB not yet rebuilt) and is **not** an orderable design. The existing production project under `PCIe_to_M2/` remains authoritative.

## Verified schematic milestone (2026-12-22)

The isolated prototype in `experiments/native-redraw/prototype/` now holds a **100% native EasyEDA Pro 4.1.128 single-board schematic** (`Schematic1` / `P1` + empty `PCB1`; unused `Schematic2` and `PCB1_1` removed):

- **Components in native netlist**: `27/27`
  - 19 BOM parts from the official EasyEDA Pro system library (relocated inside the A4 sheet frame; `REN1` fixed to `Name='={Value}'`).
  - `J2` (`C601195`, official 69-pad footprint `CONN-SMD_91302-32-067RDM`): 67 signal pads plus 2 symmetric SMD hold-down tabs both numbered `76` wired to `GND`; all 21 unconnected pins flagged No-Connect via `sch_SourcePin.setNoConnect`.
  - `L1` (`C3002649` / `CKST0605-6.8uH/M`), `J1` (64-pin PCIe x8 mechanical / x4 active edge connector), and `H3`–`H7` (mounting/locating holes): built as **100% native EasyEDA Pro 4.1.128 `.elibz2` packages** matching verified production pad geometries from `PCIe_to_M2/pcb/PCIe_to_M2.epcb2`, then placed via the official CLI API `sch_SourcePrimitiveComponent.addFromLibraryFile` with zero KiCad import.
- **Pin-to-net parity**: `184/184` matched (`183` rows from `docs/assets/native-redraw/reference-pins.csv` + `J2:76 -> GND`), `0` mismatches.
- **Native schematic DRC**: `0` errors, `0` warnings (fresh reopen after `waitForPersistReady` + `waitForReady` + `waitForAllDocsConsistent`).
- **Project hygiene**: `python3 tools/audit_eprj3_hygiene.py --fix` passed with `0` tombstones and `0` drift.
- **Reusable verification gate**: `tools/verify_native_schematic.py` checks single-board structure, fresh headless reopen, `27/27` components, `184/184` pin-to-net parity, BOM invariants (`L1=C3002649`, `J2=C601195`, `REN1 Name='={Value}'`, `J1`/`H3`–`H7` `Add into BOM='no'`), and `0` native DRC items.

## Key technical lessons learned (EasyEDA Pro 4.1.128 headless CLI)

1. **Always drain writes and verify on a fresh reopen**: Call `eda.sch_SourceDocument.waitForPersistReady({projectId})` after mutations; before reading netlist/DRC in a new session, wait for `eda.dmt_Project.waitForReady()` and `eda.sch_Document.waitForAllDocsConsistent()`.
2. **Headless library limitations (`project` library)**: `lib_Symbol.openInEditor` / `lib_Footprint.openInEditor` throw in headless CLI mode, and `updateDocumentSource` returns `false` even on unmodified `project`-library sources.
3. **Working native library path**: Exported EasyEDA Pro `.elibz2` archives are plain ZIPs containing `device2.json` and a `.elibu` JSON-lines file (`DOCHEAD` + `META` + `CANVAS` + `PART`/`PIN`/`RECT` + `PAD`). Packaging native components as `.elibz2` and calling `sch_SourcePrimitiveComponent.addFromLibraryFile` (explicitly marked `@recommendedFor cli` in `api-types.d.ts`) creates fully valid, DRC-clean native devices.
4. **Source API parameter quirks**:
   - `sch_SourcePrimitiveWire.add` requires `line: [x1, y1, x2, y2]` (not `points`).
   - `sch_SourcePin.setNoConnect` requires `pinId` (not `pinNumber`).
   - `sch_SourcePrimitiveComponent.update` requires `properties: { Name: '={Value}' }` to fix `ATTRMATCHCODE`.
5. **`.d.ts` vs live worker mismatch**: On EasyEDA Pro `4.1.128`, `lib_Device.create`'s live worker signature accepts `(projLib, name, {libraryUuid, uuid}, {libraryUuid, uuid}, undefined, desc, props)`, differing from the bundled `api-types.d.ts` JSDoc.

## Next steps (PCB reconstruction)

Schematic completion does **not** establish layout, impedance, clearance, or coupon eligibility. JLC's published free-coupon rules also exclude panelized boards and controlled impedance.

1. Sync the verified `Schematic1` into `PCB1.epcb2`.
2. Configure the 4-layer `JLC04161H-3313` stackup and design rules (`SAFE: default 0.200 mm`, `COPPER: copper0 0.500 mm`).
3. Place all 27 components at verified production coordinates and explicitly verify clearance between `J2` pin-76 hold-down tabs and `RPEDET1` (`+0.800 mm` budget), `U1` ↔ `CBOOT1` (`+0.461 mm`), and `U1` ↔ `CIN1` (`+0.2828 mm`).
4. Route 85 Ω (`0.1575/0.1524 mm`) 0/45/90° differential pairs, power, and 11 `J1` GND stitching vias; pour copper, rebuild teardrops, and run full native PCB DRC plus all repo audit scripts.
