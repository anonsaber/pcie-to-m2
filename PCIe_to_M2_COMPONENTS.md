# PCIe x4 to M.2 M-Key Component Choices

This document records the current component direction for the next implementation pass. It is not a final BOM.

## 1. M.2 Socket

Preferred part:

- Manufacturer: TE Connectivity
- Part number: `1-2199230-5`
- Description: M.2 NGFF, M-key, 67 position, 0.5 mm pitch, right-angle SMT socket
- Height: 4.2 mm
- Contact mating plating: gold
- Relevant source: https://www.te.com/en/product-1-2199230-5.html
- Current sourcing note: LCSC `C590854` currently has useful EasyEDA footprint data but is no longer the JLC-first production favorite if `C601195` passes the substitution and BOM/CPL checks.

Why this part:

- It matches the required M-key 2280 NVMe target and the user-confirmed M-key MT7916 compatibility direction, pending exact card pinout and mechanical checks.
- It matches the requested 4.2 mm connector height.
- TE lists it as a 67-position M.2 connector with 0.5 mm centerline and M keying.

Implementation note:

- KiCad's bundled libraries include M.2 card-edge module outlines, but not a verified socket footprint for this exact TE part.
- A production-candidate footprint has been generated at `Production.pretty/TE_1-2199230-5_M2_M-Key_4.2mm_LCSC_C590854.kicad_mod` from LCSC/EasyEDA package data.
- The generated footprint is tracked in `PCIe_to_M2_M2_FOOTPRINT_AUDIT.md`.
- This TE/C590854 candidate is now kept as a geometry fallback; the current PCB `J2` uses the JLC-native `C601195` candidate.
- Because JLCPCB/LCSC sourcing is now preferred, evaluate JLC-native alternates before locking `J2`:
  - UMAX `91302-42-067RDM`, JLCPCB `C601195`, preferred substitution candidate because its downloaded missing-pad pattern matches the current M-key footprint and its downloaded drawing confirms the 4.2 mm / 67-contact / M-key family.
  - SOFNG `PCIE-67P42H`, JLCPCB `C19188865`, paused because its downloaded missing-pad pattern does not match the current M-key footprint.

## 2. PCIe Edge Fingers

Preferred library reference:

- KiCad footprint library: `Connector_PCBEdge:BUS_PCIexpress_x8` for x8 mechanical edge reference, plus `Connector_PCBEdge:BUS_PCIexpress_x4` for active x4 pad-span checks
- KiCad library reference page: https://kicad.github.io/footprints/Connector_PCBEdge.html

Implementation note:

- The standard KiCad/JLC `Connector_PCBEdge` geometry is the acceptable edge reference, not arbitrary hand-drawn geometry.
- The bundled KiCad PCIe x8 footprint is used as the mechanical outline reference for the full insertable edge.
- The bundled KiCad PCIe x4 footprint is useful for active x4 pad-span and x4-slot relief checks.
- The actual board outline follows `SPEC-PCIE-to-M.2.dxf` mechanical intent, with the documented allowance for J1-region horizontal micro-adjustment.
- The design keeps only x4 electrical copper while preserving x8 mechanical length; the remaining x4-length span is dummy mechanical and copper-free.
- The middle relief cutout between active x4 and dummy span is retained for x4-slot physical compatibility.
- A production-candidate J1 footprint is now placed on the PCB: `Production:PCIe_x8_mech_x4_active_edge_candidate`.
- The candidate footprint uses KiCad's standard `BUS_PCIexpress_x4` pad convention: A pads on `B.Cu`, B pads on `F.Cu`, with short `A1` and `B31` pads.
- The first A/B orientation check passes by KiCad convention: front/component-side export shows the `B` pads and mirrored back-side export shows the `A` pads.
- JLCPCB/JLC manufacturing acceptance is conditional, mainly because the board is about `110 mm x 38 mm` and JLCPCB's gold-finger help says chamfers are not available on boards smaller than `5 cm x 5 cm`.
- J1 edge-finger work is tracked in `PCIe_to_M2_J1_EDGE_FINGER_AUDIT.md`.
- J1 manufacturing acceptance is tracked in `PCIe_to_M2_J1_MANUFACTURING_CHECK.md`.
- DXF synchronization rules are tracked in `PCIe_to_M2_DXF_SYNC_POLICY.md`.
- The x8 dummy span remains mechanical only and must not gain exposed copper.

## 3. Buck Regulator

Preferred part for the first working prototype:

- Manufacturer: Richtek
- Part number: `RT8296AHZSP`
- Description: 4.5 V to 23 V input, 3 A synchronous step-down DC/DC converter
- Package: SOP-8 / PSOP-8 exposed pad
- Relevant source: https://www.richtek.com/assets/product_file/RT8296A/DS8296A-07.pdf
- Current sourcing note: no public JLCPCB `RT8296AHZSP` part page has been found in the latest sourcing pass, so this is an electrical baseline but a sourcing exception.

Why this part:

- The user has tested an `RT8296AHZSP`-based 12 V to 3.3 V implementation as usable.
- Richtek's evaluation board for `RT8296AHZSP` uses 12 V input, 3.3 V output, and 3 A max output current.
- 3 A lowers the power-stage size, heat, inductor current requirement, and output capacitor burden.
- The package family matches the compact exposed-pad SOIC-style buck island already reserved in the review PCB.

Implementation note:

- Final buck component values should start from the Richtek RT8296A datasheet and evaluation-board 3.3 V / 3 A example, then be checked against the selected inductor and capacitors.
- First-pass RT8296A values, ripple, peak-current, and thermal checks are now tracked in `PCIe_to_M2_RT8296A_FIRST_PASS.md`.
- First-pass BOM candidates for the RT8296A power stage and nearby passives are tracked in `PCIe_to_M2_BOM_CANDIDATES.md` and `bom/PCIe_to_M2_first_pass_bom_candidates.csv`.
- The current PCB shows regulator placement intent only, but U1 pad nets now follow the RT8296A pin functions:
  - Pin 1 `BOOT` -> bootstrap network.
  - Pin 2 `VIN` -> `+12V`.
  - Pin 3 `SW` -> inductor switching node.
  - Pin 4 `GND` -> `GND`.
  - Pin 5 `FB` -> feedback divider.
  - Pin 6 `COMP` -> compensation network.
  - Pin 7 `EN` -> enable network.
  - Pin 8 `SS` -> soft-start capacitor.
  - Exposed pad -> `GND`.
- The buck switching node must be kept away from PCIe differential pairs and REFCLK.
- If JLCPCB assembly is required without sourcing exceptions, evaluate JLC-native buck alternates first: Axelite `AX3484ESA` / `C211632`, then Fitipower `FR8209SPCTR` / `C248609`, with MP2307-family `C6306034` as a parallel lead. Page-only `C3040883` should not be footprint-locked unless its library data is obtained.

## 4. Passives And Indicators

Current direction:

- Use 0603 or larger passives where practical to keep hand-rework possible.
- Omit the +3.3 V power LED in the lean review layout unless it becomes useful later.
- Use a DAS/DSS# activity LED referenced to +3.3 V through a resistor.
- Use local decoupling near the M.2 socket, but do not overfill the connector escape area with capacitors.
- Current review direction is four small M.2 local decoupling placeholders in a compact group, plus the RT8296 buck regulator's own local input/output, feedback, compensation, soft-start, enable, and bootstrap passives.
- The PCB now uses first-pass candidate footprint sizing for `L1`, `CIN1/CIN2`, and `COUT1/COUT2`, so the buck layout is closer to real physical occupancy than the earlier small review placeholders.
- The reference adapter image is used as layout inspiration for compact small passives and LED/resistor groupings, not as a requirement to add a large can capacitor.

Implementation note:

- LED resistor values are placeholders until LED color/current is selected.
- M.2 decoupling capacitor count and values must be reviewed against the final module rail layout.
- A large separate bulk capacitor is intentionally not part of the current review layout.

## 5. Not Yet Locked

- Exact M.2 socket land pattern: candidate placed, but not yet TE/JLC-verified or BOM-locked.
- Exact M.2 socket sourcing: `C601195` is now placed as `J2` and has drawing support, but still needs pin-1/front-side insertion confirmation and JLC BOM/CPL acceptance; `C590854` remains a geometry fallback with stock risk; `C19188865` is paused due to key-gap mismatch.
- Buck power-stage candidates now exist, but exact footprints, stock, price, assembly class, and substitution behavior are not BOM-locked.
- Exact buck sourcing: RT8296A remains the electrical baseline; JLC-native alternates need datasheet comparison before any regulator change.
- Preferred first-pass inductor candidate is `C3002639` / `CKST0603-10uH/M`; verify pad geometry, height, saturation current, and thermal behavior before footprint lock.
- Preferred input capacitor candidate is `C5449000` / `10 uF 50 V X7R 1206`; verify DC-bias behavior and assembly availability.
- Preferred output capacitor candidate is `C129302` / `22 uF 16 V X5R 0805`; verify DC-bias behavior and whether 0805 is enough for transient margin.
- Buck first-pass values are documented, but compensation verification after exact L/C selection is still open.
- Exact JLC/LCSC part numbers for small resistors and LED are intentionally left open for BOM-upload selection.
- Whether final M.2 placement stays front-side or moves back-side to improve routing.
- Exact MT7916 card pinout, length/retention, and whether any non-PCIe signals are required.

## 6. JLCPCB Production Tracking

JLCPCB-oriented production decisions are tracked in `PCIe_to_M2_JLCPCB_PRODUCTION_PLAN.md`.

Current component choices in this file are candidates only. They should not be treated as BOM-locked until the production plan, verified footprints, full schematic, and JLCPCB/JLCDFM/BOM upload checks agree.

External connector, buck, MT7916, and manufacturing references are collected in `PCIe_to_M2_REFERENCES.md`.

The current +3.3 V rail sizing discussion is tracked in `PCIe_to_M2_POWER_BUDGET.md`.

First-pass RT8296A power design is tracked in `PCIe_to_M2_RT8296A_FIRST_PASS.md`.

First-pass BOM candidates are tracked in `PCIe_to_M2_BOM_CANDIDATES.md` and `bom/PCIe_to_M2_first_pass_bom_candidates.csv`.

JLC-first sourcing status is tracked in `PCIe_to_M2_JLC_SOURCING_AUDIT.md`, `PCIe_to_M2_JLC_LIBRARY_DATA_AUDIT.md`, `PCIe_to_M2_JLC_M2_SOCKET_ALTERNATE_SCREEN.md`, and `bom/PCIe_to_M2_jlc_sourcing_audit.csv`.
