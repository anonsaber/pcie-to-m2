# PCIe x4 to M.2 M-Key — Design Specification

## 1. Overview

Create a reviewable KiCad PCB design for a PCIe Gen3 x4 to M.2 M-key adapter.

The board plugs into a standard PCIe slot electrically. The unusual board shape is only due to space constraints, so the PCB outline follows the mechanical intent of `SPEC-PCIE-to-M.2.dxf`, with only the documented J1-region horizontal adjustment allowance.

This design targets PCIe Gen3 x4 only. PCIe Gen4, Gen5, and higher-speed design targets are out of scope.

The board must still be designed as a full PCIe x4 adapter even when a particular installed M.2 module uses fewer lanes internally. Lane reduction is module behavior; it must not reduce the board-edge finger span, M.2 lane connections, x4 routing plan, or x4 review criteria.

The primary target is an M-key 2280 NVMe SSD. A user-confirmed M-key MT7916 module is also a compatibility target, provided its exact card pinout uses the M-key PCIe pins and does not require unsupported extra interfaces.

The first deliverable is a reviewable PCB drawing, not a final production package. Gerbers, drill files, BOM, CPL, and final fabrication notes are not part of this first stage.

Every PCB review pass must include a user-facing discussion image that is easy to inspect in chat: high-contrast line/text colors, visible key component labels, centered board framing, minimal whitespace, no long internal annotation clutter, and no non-PCB reference frames or outside construction lines.

### Sourcing

- Prefer JLCPCB/LCSC parts with public JLCPCB/LCSC pages, EasyEDA symbol/footprint data, datasheets, SMT assembly support, and a clear PCBA class.
- If a JLCPCB/LCSC-supported part is available and technically acceptable, use it before considering Taobao, independent distributors, consignment, or hand assembly.
- Use Taobao, JLC global sourcing, consignment, DigiKey, or hand assembly only as an explicit exception for critical parts that do not have a suitable JLCPCB/LCSC path.
- Current sourcing policy and exceptions are tracked in `../production/BOM.md`.

## 2. Mechanical Requirements

- Board outline must follow the mechanical intent of `SPEC-PCIE-to-M.2.dxf`.
- The DXF-derived overall board silhouette/profile is a hard constraint.
- The maximum board height from the DXF is locked and must not be increased or reduced to make routing easier.
- The J1 PCIe edge-finger region is allowed local horizontal adjustment by about `2-3 mm` when needed for contact alignment or manufacturability.
- J1-region adjustment may include nearby PCIe key/notch board-frame details, but it must not change maximum height, insertion-edge height, or the overall board profile.
- If KiCad `Edge.Cuts` is changed around J1, `SPEC-PCIE-to-M.2.dxf` must be synchronized in the same pass when safe; if not safe, the unsynchronized delta must be recorded in project notes.
- The synchronized DXF is a manufacturing outline exchange file: it contains only the current `Edge.Cuts` line/arc geometry, without dimensions, notes, construction geometry, or mounting-hole entities. Run `tools/verify_outline_sync.py` after either outline representation changes; it must pass both PCB-to-DXF and DXF-to-PCB comparisons.
- No PCIe bracket is required.
- M.2 module should install on the front/component side whenever practical; if routing or mechanical constraints make that difficult, placing the M.2 module on the back side is allowed.
- M.2 target modules are M-key. The main mechanical target is 2280 NVMe; the user-confirmed M-key MT7916 module must be checked against its own length, retention, and keep-clear needs.
- M.2 connector target is a common 4.2 mm-height M-key socket.
- M.2 retention uses an M2 screw and grounded standoff.
- The two optional general-purpose 3 mm mounting holes formerly shown at the upper-left and upper-right corners are removed. Do not restore them; only the M.2 module retention structure is required.
- M.2 connector and 2280 mounting hole may be adjusted slightly to meet standard 2280 mechanical fit. Non-2280 M-key modules may need a separate retention decision before fabrication.
- No heatsink structure is required.

## 3. PCIe Edge Requirements

- The acceptable PCIe edge geometry source is a standard `Connector_PCBEdge` template from KiCad or JLCPCB/JLC, not an arbitrary hand-drawn edge.
- Mechanically, the lower edge is treated as an x8-length PCIe edge so it can align with x8 slot mechanics.
- Electrically, only the active PCIe x4 contact span gets edge fingers and copper.
- The remaining x4-length span is dummy mechanical material only and must not have edge fingers, exposed copper, or gold-finger plating.
- The x8 mechanical edge may include the project-specific middle relief cutout needed for x4-slot physical compatibility, while still following the standard x8 template for overall length, insertion edge, bevel/key conventions, and right-end position.
- The PCIe edge-finger vertical position and finger height are fixed by the connector template and must not change.
- If required for standard PCIe contact alignment or layout cleanup, the x8 mechanical edge and active x4 finger span may be optimized left/right by about 2-3 mm.
- Any PCIe edge adjustment is horizontal-only; it must not change the board height, edge-finger height, insertion-edge height, or overall board profile.
- Edge finger finish target is a JLCPCB/JLC gold-finger process with plating on the active x4 span only; hard gold is preferred for repeated insertion, while ENIG-only is acceptable only if explicitly accepted as a low-cycle prototype finish.
- In this document, bevel/chamfer means a sloped cut through the PCB thickness at the J1 insertion edge; it is not a top-view board-outline change or PCIe key/notch change.
- The active x4 span is the critical bevel/contact area. If the vendor bevels more of the J1 insertion edge mechanically, the x8 dummy span must still remain copper-free, soldermask-covered, and unplated.
- Edge-finger copper, mask opening, and keepout must be obvious in the PCB drawing.

## 4. Electrical Requirements

### Signals In Scope

Connect the standard PCIe slot signals needed for one M-key PCIe endpoint module, while preserving a full x4 design:

- PCIe lane 0 differential TX/RX pairs.
- PCIe lane 1 differential TX/RX pairs.
- PCIe lane 2 differential TX/RX pairs.
- PCIe lane 3 differential TX/RX pairs.
- PCIe reference clock pair.
- PERST# reset.
- CLKREQ# / PEWAKE# sideband signals as needed by the M.2 socket.
- PEDET for PCIe mode.
- DAS/DSS# for the activity LED.
- GND.
- +12V from the PCIe slot.
- +3.3V generated on board for the M.2 module.

### Signals Out Of Scope

The current scope does not add USB, Bluetooth, UART, vendor GPIO, or other non-PCIe module support. If the exact MT7916 card needs USB for Bluetooth or management, that function is out of scope until explicitly added to the pin map and schematic.

Do not add SMBus management, redriver, retimer, hot-swap controller, or PCIe bifurcation logic in this stage.

### Power

- Input power comes from the PCIe slot +12V pins.
- Generate +3.3V on board with a buck regulator.
- M.2 module +3.3V power budget is 3A for the first working prototype.
- The 3A target uses the selected `RT8296AHZSP` / JLCPCB `C259730` buck regulator and is intended to lower design difficulty.
- Treat this as a lean prototype target, not a guarantee for every high-power NVMe SSD or every high-power wireless module.
- The intended M.2 MT7916 direction is currently treated as about `9W` maximum, with `3A` recommended and `2.5A` minimum supply guidance from M.2-class references. Keep the board design target at `3A`; see Section 6 (Power Budget).
- Full-load Wi-Fi transmit and thermal testing are required before treating MT7916 use as production-ready.
- Include the local input and output capacitors required by the buck design.
- Do not add a large visible bulk capacitor placeholder in the review layout unless a later power design specifically requires one.
- Include local M.2 socket decoupling near the connector.
- The +3.3V power LED is optional and may be omitted to reduce clutter.
- Add an activity LED driven from the M.2 DAS/DSS# signal.

### PCB Implementation

- Use a clean KiCad project.
- Use a 4-layer, 1.6 mm board setup.
- Target 85 ohm differential impedance for PCIe Gen3 differential pairs.
- Keep a continuous GND reference under PCIe high-speed pairs wherever practical.
- Keep high-speed paths short and minimize layer changes.
- Prefer placing the M.2 connector and M.2 standoff on the front side, but allow a back-side M.2 placement if it substantially improves routing or mechanical fit.
- Place the buck regulator area and LEDs on the front side unless a later reviewed layout requires otherwise.
- Place the buck regulator area near the PCIe +12V input while keeping it clear of the M.2 insertion area.

### Design Control

- The electrical pin mapping is controlled by Section 5 (Pin Map). PCB routing must not intentionally change lane order, P/N polarity, or sideband behavior without updating that section first.
- PCB routing and layout constraints are controlled by `LAYOUT.md`.

## 5. Pin Map

The design target is a standard PCIe slot electrically, mapped to one M-key PCIe endpoint module through a full PCIe Gen3 x4 interface. The primary target remains an M-key 2280 NVMe SSD; a user-confirmed M-key MT7916 module is also a compatibility target if its exact pinout uses the same M-key PCIe pins.

Signal names are endpoint-oriented: `PET*` is the endpoint transmit direction and `PER*` is the endpoint receive direction.

### 5.1 PCIe Edge Connector Scope

- Active electrical span: PCIe x4 only.
- Dummy span: mechanical only, no exposed copper.
- Edge finish target: JLCPCB/JLC gold-finger process with plating on active x4 only; hard gold preferred for repeated insertion, ENIG-only only if accepted as a low-cycle prototype finish.
- Target speed: PCIe Gen3 x4.
- The PCB, gold fingers, M.2 lane pins, and routing plan remain x4 even if a specific module enumerates as x1 or otherwise uses fewer lanes.

### 5.2 High-Speed Pairs

| Function | PCIe edge pads | Net names | M.2 socket pads | Notes |
| --- | --- | --- | --- | --- |
| PCIe lane 0 endpoint TX | A16 / A17 | `PET0_N` / `PET0_P` | 47 / 49 | Route as one 85 ohm differential pair. |
| PCIe lane 0 endpoint RX | B18 / B19 | `PER0_N` / `PER0_P` | 41 / 43 | Route as one 85 ohm differential pair. |
| PCIe lane 1 endpoint TX | A21 / A22 | `PET1_N` / `PET1_P` | 35 / 37 | Route as one 85 ohm differential pair. |
| PCIe lane 1 endpoint RX | B23 / B24 | `PER1_N` / `PER1_P` | 29 / 31 | Route as one 85 ohm differential pair. |
| PCIe lane 2 endpoint TX | A25 / A26 | `PET2_N` / `PET2_P` | 23 / 25 | Route as one 85 ohm differential pair. |
| PCIe lane 2 endpoint RX | B27 / B28 | `PER2_N` / `PER2_P` | 17 / 19 | Route as one 85 ohm differential pair. |
| PCIe lane 3 endpoint TX | A29 / A30 | `PET3_N` / `PET3_P` | 11 / 13 | Route as one 85 ohm differential pair. |
| PCIe lane 3 endpoint RX | B31 / B32 | `PER3_N` / `PER3_P` | 5 / 7 | Route as one 85 ohm differential pair. |
| Reference clock | A13 / A14 and B14 / B15 | `REFCLK_P` / `REFCLK_N` | 55 / 53 | Use one clean pair; do not add AC coupling capacitors. |

For any x1-only M-key module, lane 0 is the expected active lane. Lanes 1-3 still stay connected and routed for the board's x4 design target.

### 5.3 Sideband Signals

| Function | PCIe side | Net name | M.2 side | Notes |
| --- | --- | --- | --- | --- |
| Reset | A11 | `PERST#` | 50 | Direct connection. |
| Clock request | route from PCIe sideband source | `CLKREQ#` | 52 | Direct connection if present on host slot/interface. |
| Wake | B11 | `PEWAKE#` | 54 | Direct connection. |
| PCIe detect | local 3.3V pull-up / strap | `PEDET` | 69 | Use pull-up per M.2 Socket 3 PCIe mode needs. |
| Activity LED | M.2 pad 10 | `DAS_DSS#` | LED circuit | Activity LED is referenced to 3.3V through a resistor. |
| Presence | PCIe presence pins | `PRSNT#` | local edge behavior | Tie presence pins according to the x4 card expectation. |

### 5.4 Power And Ground

| Function | PCIe edge pads | Net name | M.2 socket pads | Notes |
| --- | --- | --- | --- | --- |
| Input power | PCIe +12V pads | `+12V` | buck input | Use +12V as the main input source. |
| Generated module rail | buck output | `+3V3` | 2, 4, 12, 18, 70, 72, 74 and other required 3.3V pads | First prototype budget is 3A for the installed M.2 module. |
| Slot 3.3V sense/sideband | PCIe 3.3V pads | `PCIE_3V3_SLOT` | optional sideband only | Do not use this as the main M.2 module power source. |
| Ground | PCIe and M.2 GND pads | `GND` | all M.2 GND pads and standoff | Keep continuous reference under high-speed pairs. |

### 5.5 Routing Rules

- Do not swap lane numbers unless explicitly reviewed.
- Do not swap P/N polarity unless explicitly reviewed and documented.
- Keep each differential pair together from breakout to connector.
- Minimize vias on Gen3 pairs; if a pair changes layers, both members change together.
- Maintain GND reference continuity under every high-speed pair.
- Keep the buck switching node away from REFCLK and PCIe differential pairs.
- Keep x8 dummy span free of copper and mask openings.

### 5.6 Pre-Fabrication Verification

- Confirm PCIe edge pad numbering and side orientation against the final mechanical orientation.
- Confirm the selected M.2 socket footprint against the actual connector datasheet and land pattern.
- Confirm the exact MT7916 card pinout before claiming support; this board does not currently route USB/Bluetooth-specific signals.
- Confirm the buck regulator part, inductor, compensation, soft-start, and output capacitance from the selected regulator datasheet.
- Confirm gold-finger finish and bevel manufacturing notes with the chosen PCB vendor.

## 6. Power Budget

This section records the current +3.3 V power-budget reasoning for the first working prototype.

### 6.1 Current Decision

- Keep the on-board +3.3 V rail target at `3 A`.
- The selected buck regulator is `RT8296AHZSP` / JLCPCB `C259730`.
- Do not reduce the design target to `2.5 A`, even if a specific M.2 MT7916 reference lists `2.5 A` as the minimum supply requirement.

### 6.2 MT7916 Interpretation

The current MT7916 power understanding has two different evidence classes:

| Evidence | Mechanical / Interface Caveat | Power Information | Interpretation |
| --- | --- | --- | --- |
| User-provided correction for the intended M.2 PCIe version | Treated as closer to the intended target than the earlier mini PCIe reference. Exact user card datasheet still needed. | Max power about `9 W`; minimum supply requirement about `2.5 A`. | This makes the 3 A buck direction reasonable for a first prototype. |
| Public AsiaRF AW7916-AED M.2 AE-key MT7916 module page | Public source is M.2 AE-key, not the user-confirmed M-key card. Use only as a power-class reference. | `3.3 V +/-5%`, max power `9 W`, recommended `3 A`, minimum `2.5 A`. | Corroborates that a M.2 MT7916-class module can fit within a 3 A rail, with limited margin. |
| Earlier MT7916 mini PCIe-class references | Not the intended M.2 card form factor. | More conservative current guidance was seen. | Keep only as a conservative warning, not as the primary requirement. |

### 6.3 Current Calculation

For a `9 W` module powered from `3.3 V`:

```text
I = P / V = 9 W / 3.3 V = 2.73 A
```

So a `3 A` rail leaves roughly:

```text
3.00 A - 2.73 A = 0.27 A
```

That is about `9%` current headroom before considering regulator tolerance, thermal derating, transient load, capacitor DC bias, and board copper temperature.

### 6.4 Practical Consequence

- `3 A` is acceptable as the first-prototype target for the intended M.2 MT7916 direction.
- `3 A` is still not a large-margin universal rail.
- Full-load Wi-Fi transmit testing, startup testing, and RT8296AHZSP thermal checks remain required.
- This power budget does not prove that every high-power NVMe SSD will work.

### 6.5 Design Rule

Use `3 A` as the first-prototype design target because it balances:

- the selected RT8296AHZSP / C259730 direction,
- the compact board area,
- the M.2 MT7916 power-class reference,
- the need to keep the PCB manufacturable and routeable.

If the first prototype browns out, overheats, or fails under burst load, revisit the buck layout, thermal copper, inductor current rating, output capacitance, and module choice before increasing the rail target.

## 7. First-Stage Acceptance Checks

- PCB outline visually matches the DXF-derived shape.
- DXF-derived maximum board height and overall silhouette are preserved.
- Active x4 PCIe edge fingers are present.
- Any active x4 edge-finger optimization is horizontal-only and stays within the allowed 2-3 mm range.
- x8 dummy span has no exposed copper.
- J1 manufacturing acceptance is tracked in `../production/PRODUCTION.md`; JLCPCB/JLC acceptance is not complete until Gerber/JLCDFM or support review clears the gold-finger/chamfer details.
- M.2 connector and 2280 mounting location are visible and mechanically plausible.
- The drawing remains visibly x8-mechanical / x4-active at the PCIe edge, even if a reviewed installed module may only use lane 0.
- Buck regulator area, reduced M.2 local decoupling, and activity LED are visible.
- KiCad DRC can be run on the first-stage PCB.
- The PCB drawing is suitable for review before producing fabrication outputs.
- A clear centered discussion SVG/PNG is generated for visual review, with readable labels, without excess blank canvas, and without non-PCB outside reference lines.
- Confirm PCIe edge pad numbering and side orientation against the final mechanical orientation.
- Confirm the selected M.2 socket footprint against the actual connector datasheet and land pattern.
- Confirm the exact MT7916 card pinout before claiming support; this board does not currently route USB/Bluetooth-specific signals.
- Confirm the buck regulator part, inductor, compensation, soft-start, and output capacitance from the selected regulator datasheet.
- Confirm gold-finger finish and bevel manufacturing notes with the chosen PCB vendor.

## 8. References

- Reference matrix for connector, power, MT7916, and manufacturing sources: `../references/PCIe_to_M2_REFERENCES.md`
- PCB routing and layout constraints: `LAYOUT.md`
- J1 mechanical rules and DXF sync policy: `LAYOUT.md`
- J1 manufacturing and JLCPCB production plan: `../production/PRODUCTION.md`
- Sourcing policy and BOM: `../production/BOM.md`
- PCI-SIG PCI Express M.2: https://pcisig.com/specification-overview/pci-express-m2
- congatec AN43 M.2 Socket 3 pinout: https://www.congatec.com/fileadmin/user_upload/Documents/Application_Notes/AN43_M.2_Pinout_Descriptions_and_Reference_Designs.pdf
- OCP PCIe M.2 Carrier Card: https://www.opencompute.org/documents/facebook-microsoft-pcie-m2-carrier-card
- LCSC TE 1-2199230-5 / C590854 M.2 socket (geometry reference): https://item.szlcsc.com/618718.html
- JLCPCB C601195 UMAX 91302-42-067RDM M.2 socket (placed on PCB): https://jlcpcb.com/partdetail/UMAX-91302_42067RDM/C601195
- Example M.2 MT7916-family power reference: https://asiarf.com/product/wi-fi-6e-m-2-ae-key-module-mt7916-aw7916-aed/
