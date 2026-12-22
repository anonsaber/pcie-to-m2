# Native redraw experiment

The owner authorized a from-scratch JLC EDA redraw. This is an unfinished experiment and is not an orderable design. The existing production project remains authoritative.

On 2026-12-22, an empty project was created using EasyEDA Pro 4.1.128 and a separate copied workspace was opened headlessly. An attempt to create a board produced two boards in the copied workspace. The extra board and project initialization behavior require investigation before the workspace can serve as the redraw. No electrical components, wires, PCB routing or copper have been recreated. Do not use the empty workspace for manufacturing.

The existing schematic was opened in an isolated copy, its document consistency was awaited and its native JLCEDA netlist was extracted. The [pin reference](assets/native-redraw/reference-pins.csv) lists the source netlist's 27 component records, including non-BOM connector and flag records, and their pin assignments. Empty nets are preserved. This is a reference for subsequent comparison, not an independent certification of interface correctness. The native netlist is generated from the existing design, including accepted deviations and any existing errors.

Next work must create a clean single-board project, place and validate the exact approved library components, recreate every schematic connection and compare the native pin netlist against this reference, then rebuild the PCB and verify the prior electrical, geometric, manufacturing and mechanical budgets. A matching netlist does not establish correct layout or physical performance. Native CLI creation alone does not establish eligibility for the EDA coupon. JLC's published free rules also exclude the current panel and impedance choices.
