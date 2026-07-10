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
- Current sourcing note: The current PCB `J2` uses the JLC-native `C601195` candidate; the TE `1-2199230-5` remains an out-of-band option if needed.

Why this part:

- It matches the required M-key 2280 NVMe target and the user-confirmed M-key MT7916 compatibility direction, pending exact card pinout and mechanical checks.
- It matches the requested 4.2 mm connector height.
- TE lists it as a 67-position M.2 connector with 0.5 mm centerline and M keying.

Implementation note:

- KiCad's bundled libraries include M.2 card-edge module outlines, but not a verified socket footprint for this exact TE part.
- A production-candidate footprint has been generated at `Production.pretty/TE_1-2199230-5_M2_M-Key_4.2mm.kicad_mod` from LCSC/EasyEDA package data.
- The generated footprint is tracked in `PCIe_to_M2_M2_FOOTPRINT_AUDIT.md`.
- The earlier TE candidate is kept as a geometry reference; the current PCB `J2` uses the JLC-native `C601195` candidate.
  - Because JLCPCB/LCSC sourcing is now preferred, the JLC-native `C601195` candidate is the J2 path:
  - UMAX `91302-42-067RDM`, JLCPCB `C601195`, preferred candidate because its downloaded missing-pad pattern matches the current M-key footprint and its downloaded drawing confirms the 4.2 mm / 67-contact / M-key family.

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

Selected part for the first working prototype:

- Manufacturer: Axelite
- Part number: `AX3484ESA`
- JLCPCB number: `C211632`
- Description: 4.75 V to 23 V input, 3 A synchronous step-down DC/DC converter
- Package: ESOP-8 exposed pad
- Relevant sources:
  - JLCPCB `C211632`: https://jlcpcb.com/partdetail/AxeliteTech-AX3484ESA/C211632
  - AX3484 public datasheet mirror: https://www.micro-bridge.com/data/Axelite/AX3484.pdf
  - Local EasyEDA data: `datasheets/easyeda/C211632.bettereasy.json`
- Sourcing: JLCPCB-native, EasyEDA library available, SMT assembly supported, Economic/Standard PCBA.

Why this part:

- JLCPCB-native part with full SMT assembly support — no sourcing exception required.
- 3 A / 4.75–23 V / ~350 kHz synchronous buck with ESOP-8 exposed-pad package.
- Pinout confirmed compatible with the existing U1 review footprint: BS(1), IN(2), SW(3), GND(4), FB(5), COMP(6), EN(7), SS(8), EP(GND).
- 3 A lowers the power-stage size, heat, inductor current requirement, and output capacitor burden.
- The package family matches the compact exposed-pad buck island already reserved in the review PCB.

Implementation note:

- Final buck component values must be verified against the AX3484 datasheet. Starting values from the earlier baseline are placeholders until confirmed.
- AX3484ESA first-pass values are tracked in `PCIe_to_M2_AX3484ESA_FIRST_PASS.md`.
- First-pass BOM candidates for the power stage and nearby passives are tracked in `PCIe_to_M2_BOM_CANDIDATES.md` and `bom/PCIe_to_M2_first_pass_bom_candidates.csv`.
- U1 pad nets follow AX3484ESA pin functions:
  - Pin 1 `BS` -> bootstrap network.
  - Pin 2 `IN` -> `+12V`.
  - Pin 3 `SW` -> inductor switching node.
  - Pin 4 `GND` -> `GND`.
  - Pin 5 `FB` -> feedback divider.
  - Pin 6 `COMP` -> compensation network.
  - Pin 7 `EN` -> enable network.
  - Pin 8 `SS` -> soft-start capacitor.
  - Exposed pad -> `GND`.
- The buck switching node must be kept away from PCIe differential pairs and REFCLK.

## 4. Passives And Indicators

Current direction:

- Use 0603 or larger passives where practical to keep hand-rework possible.
- Omit the +3.3 V power LED in the lean review layout unless it becomes useful later.
- Use a DAS/DSS# activity LED referenced to +3.3 V through a resistor.
- Use local decoupling near the M.2 socket, but do not overfill the connector escape area with capacitors.
- Current review direction is four small M.2 local decoupling placeholders in a compact group, plus the AX3484ESA buck regulator's own local input/output, feedback, compensation, soft-start, enable, and bootstrap passives.
- The PCB now uses first-pass candidate footprint sizing for `L1`, `CIN1/CIN2`, and `COUT1/COUT2`, so the buck layout is closer to real physical occupancy than the earlier small review placeholders.
- The reference adapter image is used as layout inspiration for compact small passives and LED/resistor groupings, not as a requirement to add a large can capacitor.

Implementation note:

- LED resistor values are placeholders until LED color/current is selected.
- M.2 decoupling capacitor count and values must be reviewed against the final module rail layout.
- A large separate bulk capacitor is intentionally not part of the current review layout.

## 5. Not Yet Locked

- Exact M.2 socket land pattern: candidate placed, but not yet TE/JLC-verified or BOM-locked.
- Exact M.2 socket sourcing: `C601195` is now placed as `J2` and has drawing support, but still needs pin-1/front-side insertion confirmation and JLC BOM/CPL acceptance.
- Buck power-stage candidates now exist, but exact footprints, stock, price, assembly class, and substitution behavior are not BOM-locked.
- AX3484ESA / C211632 is the selected JLC-native U1 buck regulator.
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

First-pass AX3484ESA power design is tracked in `PCIe_to_M2_AX3484ESA_FIRST_PASS.md`.

First-pass BOM candidates are tracked in `PCIe_to_M2_BOM_CANDIDATES.md` and `bom/PCIe_to_M2_first_pass_bom_candidates.csv`.

JLC-first sourcing status is tracked in `PCIe_to_M2_JLC_SOURCING_AUDIT.md`, `PCIe_to_M2_JLC_LIBRARY_DATA_AUDIT.md`, `PCIe_to_M2_JLC_M2_SOCKET_ALTERNATE_SCREEN.md`, and `bom/PCIe_to_M2_jlc_sourcing_audit.csv`.
