# PCIe x4 to M.2 M-Key Requirements

## 1. Goal

Create a reviewable KiCad PCB design for a PCIe Gen3 x4 to M.2 M-key adapter.

The board plugs into a standard PCIe slot electrically. The unusual board shape is only due to space constraints, so the PCB outline follows the mechanical intent of `SPEC-PCIE-to-M.2.dxf`, with only the documented J1-region horizontal adjustment allowance.

This design targets PCIe Gen3 x4 only. PCIe Gen4, Gen5, and higher-speed design targets are out of scope.

The board must still be designed as a full PCIe x4 adapter even when a particular installed M.2 module uses fewer lanes internally. Lane reduction is module behavior; it must not reduce the board-edge finger span, M.2 lane connections, x4 routing plan, or x4 review criteria.

The primary target is an M-key 2280 NVMe SSD. A user-confirmed M-key MT7916 module is also a compatibility target, provided its exact card pinout uses the M-key PCIe pins and does not require unsupported extra interfaces.

The first deliverable is a reviewable PCB drawing, not a final production package. Gerbers, drill files, BOM, CPL, and final fabrication notes are not part of this first stage.

Every PCB review pass must include a user-facing discussion image that is easy to inspect in chat: high-contrast line/text colors, visible key component labels, centered board framing, minimal whitespace, no long internal annotation clutter, and no non-PCB reference frames or outside construction lines.

The electrical pin mapping is controlled by `PCIe_to_M2_PINMAP.md`. PCB routing must not intentionally change lane order, P/N polarity, or sideband behavior without updating that document first.

PCB routing and layout constraints are controlled by `PCIe_to_M2_LAYOUT_RULES.md`.

## 2. Mechanical Requirements

- Board outline must follow the mechanical intent of `SPEC-PCIE-to-M.2.dxf`.
- The DXF-derived overall board silhouette/profile is a hard constraint.
- The maximum board height from the DXF is locked and must not be increased or reduced to make routing easier.
- The J1 PCIe edge-finger region is allowed local horizontal adjustment by about `2-3 mm` when needed for contact alignment or manufacturability.
- J1-region adjustment may include nearby PCIe key/notch board-frame details, but it must not change maximum height, insertion-edge height, or the overall board profile.
- If KiCad `Edge.Cuts` is changed around J1, `SPEC-PCIE-to-M.2.dxf` must be synchronized in the same pass when safe; if not safe, the unsynchronized delta must be recorded in `PCIe_to_M2_DXF_SYNC_POLICY.md`.
- No PCIe bracket is required.
- M.2 module should install on the front/component side whenever practical; if routing or mechanical constraints make that difficult, placing the M.2 module on the back side is allowed.
- M.2 target modules are M-key. The main mechanical target is 2280 NVMe; the user-confirmed M-key MT7916 module must be checked against its own length, retention, and keep-clear needs.
- M.2 connector target is a common 4.2 mm-height M-key socket.
- M.2 retention uses an M2 screw and grounded standoff.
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

The current scope does not add USB, Bluetooth, UART, vendor GPIO, or other non-PCIe module support. If the exact MT7916 card needs USB for Bluetooth or management, that function is out of scope until explicitly added to the pin map and schematic.

Do not add SMBus management, redriver, retimer, hot-swap controller, or PCIe bifurcation logic in this stage.

## 5. Power Requirements

- Input power comes from the PCIe slot +12V pins.
- Generate +3.3V on board with a buck regulator.
- M.2 module +3.3V power budget is 3A for the first working prototype.
- The 3A target uses the selected `AX3484ESA` / JLCPCB `C211632` buck regulator and is intended to lower design difficulty.
- Treat this as a lean prototype target, not a guarantee for every high-power NVMe SSD or every high-power wireless module.
- The intended M.2 MT7916 direction is currently treated as about `9W` maximum, with `3A` recommended and `2.5A` minimum supply guidance from M.2-class references. Keep the board design target at `3A`; see `PCIe_to_M2_POWER_BUDGET.md`.
- Full-load Wi-Fi transmit and thermal testing are required before treating MT7916 use as production-ready.
- Include the local input and output capacitors required by the buck design.
- Do not add a large visible bulk capacitor placeholder in the review layout unless a later power design specifically requires one.
- Include local M.2 socket decoupling near the connector.
- The +3.3V power LED is optional and may be omitted to reduce clutter.
- Add an activity LED driven from the M.2 DAS/DSS# signal.

## 6. PCB Implementation Requirements

- Use a clean KiCad project.
- Start from the requirements in this document before changing the PCB.
- Follow `PCIe_to_M2_PINMAP.md` for all PCIe edge to M.2 socket connections.
- Follow `PCIe_to_M2_LAYOUT_RULES.md` for high-speed routing, power layout, and copper-exclusion rules.
- Use a 4-layer, 1.6 mm board setup.
- Target 85 ohm differential impedance for PCIe Gen3 differential pairs.
- Keep a continuous GND reference under PCIe high-speed pairs wherever practical.
- Keep high-speed paths short and minimize layer changes.
- Prefer placing the M.2 connector and M.2 standoff on the front side, but allow a back-side M.2 placement if it substantially improves routing or mechanical fit.
- Place the buck regulator area and LEDs on the front side unless a later reviewed layout requires otherwise.
- Place the buck regulator area near the PCIe +12V input while keeping it clear of the M.2 insertion area.

## 7. First-Stage Acceptance Checks

- PCB outline visually matches the DXF-derived shape.
- DXF-derived maximum board height and overall silhouette are preserved.
- Active x4 PCIe edge fingers are present.
- Any active x4 edge-finger optimization is horizontal-only and stays within the allowed 2-3 mm range.
- x8 dummy span has no exposed copper.
- J1 manufacturing acceptance is tracked in `PCIe_to_M2_J1_MANUFACTURING_CHECK.md`; JLCPCB/JLC acceptance is not complete until Gerber/JLCDFM or support review clears the gold-finger/chamfer details.
- M.2 connector and 2280 mounting location are visible and mechanically plausible.
- The drawing remains visibly x8-mechanical / x4-active at the PCIe edge, even if a reviewed installed module may only use lane 0.
- Buck regulator area, reduced M.2 local decoupling, and activity LED are visible.
- KiCad DRC can be run on the first-stage PCB.
- The PCB drawing is suitable for review before producing fabrication outputs.
- A clear centered discussion SVG/PNG is generated for visual review, with readable labels, without excess blank canvas, and without non-PCB outside reference lines.

## 9. Sourcing Requirements

- Prefer JLCPCB/LCSC parts with public JLCPCB/LCSC pages, EasyEDA symbol/footprint data, datasheets, SMT assembly support, and a clear PCBA class.
- If a JLCPCB/LCSC-supported part is available and technically acceptable, use it before considering Taobao, independent distributors, consignment, or hand assembly.
- Use Taobao, JLC global sourcing, consignment, DigiKey, or hand assembly only as an explicit exception for critical parts that do not have a suitable JLCPCB/LCSC path.
- Current sourcing policy and exceptions are tracked in `PCIe_to_M2_JLC_SOURCING_AUDIT.md`.

## 8. References

- Reference matrix for connector, power, MT7916, and manufacturing sources: `PCIe_to_M2_REFERENCES.md`
- Power budget interpretation: `PCIe_to_M2_POWER_BUDGET.md`
- J1 edge-finger audit: `PCIe_to_M2_J1_EDGE_FINGER_AUDIT.md`
- DXF synchronization policy: `PCIe_to_M2_DXF_SYNC_POLICY.md`
- PCI-SIG PCI Express M.2: https://pcisig.com/specification-overview/pci-express-m2
- congatec AN43 M.2 Socket 3 pinout: https://www.congatec.com/fileadmin/user_upload/Documents/Application_Notes/AN43_M.2_Pinout_Descriptions_and_Reference_Designs.pdf
- OCP PCIe M.2 Carrier Card: https://www.opencompute.org/documents/facebook-microsoft-pcie-m2-carrier-card
- LCSC TE 1-2199230-5 / C590854 M.2 socket: https://item.szlcsc.com/618718.html
- Example M.2 MT7916-family power reference: https://asiarf.com/product/wi-fi-6e-m-2-ae-key-module-mt7916-aw7916-aed/
