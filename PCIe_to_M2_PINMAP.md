# PCIe x4 to M.2 M-Key Pin Map

This document is the pin-mapping companion to `PCIe_to_M2_REQUIREMENTS.md`.

The design target is a standard PCIe slot electrically, mapped to one M-key PCIe endpoint module through a full PCIe Gen3 x4 interface. The primary target remains an M-key 2280 NVMe SSD; a user-confirmed M-key MT7916 module is also a compatibility target if its exact pinout uses the same M-key PCIe pins.

Signal names are endpoint-oriented: `PET*` is the endpoint transmit direction and `PER*` is the endpoint receive direction.

## 1. PCIe Edge Connector Scope

- Active electrical span: PCIe x4 only.
- Dummy span: mechanical only, no exposed copper.
- Edge finish target: JLCPCB/JLC gold-finger process with plating on active x4 only; hard gold preferred for repeated insertion, ENIG-only only if accepted as a low-cycle prototype finish.
- Target speed: PCIe Gen3 x4.
- The PCB, gold fingers, M.2 lane pins, and routing plan remain x4 even if a specific module enumerates as x1 or otherwise uses fewer lanes.

## 2. High-Speed Pairs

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

## 3. Sideband Signals

| Function | PCIe side | Net name | M.2 side | Notes |
| --- | --- | --- | --- | --- |
| Reset | A11 | `PERST#` | 50 | Direct connection. |
| Clock request | route from PCIe sideband source | `CLKREQ#` | 52 | Direct connection if present on host slot/interface. |
| Wake | B11 | `PEWAKE#` | 54 | Direct connection. |
| PCIe detect | local 3.3V pull-up / strap | `PEDET` | 69 | Use pull-up per M.2 Socket 3 PCIe mode needs. |
| Activity LED | M.2 pad 10 | `DAS_DSS#` | LED circuit | Activity LED is referenced to 3.3V through a resistor. |
| Presence | PCIe presence pins | `PRSNT#` | local edge behavior | Tie presence pins according to the x4 card expectation. |

## 4. Power And Ground

| Function | PCIe edge pads | Net name | M.2 socket pads | Notes |
| --- | --- | --- | --- | --- |
| Input power | PCIe +12V pads | `+12V` | buck input | Use +12V as the main input source. |
| Generated module rail | buck output | `+3V3` | 2, 4, 12, 18, 70, 72, 74 and other required 3.3V pads | First prototype budget is 3A for the installed M.2 module. |
| Slot 3.3V sense/sideband | PCIe 3.3V pads | `PCIE_3V3_SLOT` | optional sideband only | Do not use this as the main M.2 module power source. |
| Ground | PCIe and M.2 GND pads | `GND` | all M.2 GND pads and standoff | Keep continuous reference under high-speed pairs. |

## 5. Routing Rules For The Next PCB Pass

- Do not swap lane numbers unless explicitly reviewed.
- Do not swap P/N polarity unless explicitly reviewed and documented.
- Keep each differential pair together from breakout to connector.
- Minimize vias on Gen3 pairs; if a pair changes layers, both members change together.
- Maintain GND reference continuity under every high-speed pair.
- Keep the buck switching node away from REFCLK and PCIe differential pairs.
- Keep x8 dummy span free of copper and mask openings.

## 6. Items To Verify Before Fabrication

- Confirm PCIe edge pad numbering and side orientation against the final mechanical orientation.
- Confirm the selected M.2 socket footprint against the actual connector datasheet and land pattern.
- Confirm the exact MT7916 card pinout before claiming support; this board does not currently route USB/Bluetooth-specific signals.
- Confirm the buck regulator part, inductor, compensation, soft-start, and output capacitance from the selected regulator datasheet.
- Confirm gold-finger finish and bevel manufacturing notes with the chosen PCB vendor.
