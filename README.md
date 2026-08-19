# PCIe x4 to M.2 M-Key Adapter

PCIe Gen3 x4 to M.2 M-key NVMe adapter board, designed for JLCPCB 4-layer standard process.

## Quick Specs

| Parameter | Value |
|-----------|-------|
| Interface | PCIe Gen3 x4 → M.2 M-key |
| Board size | ~110mm × 38mm |
| Layers | 4 (JLCPCB 4-layer standard) |
| Thickness | 1.6mm |
| Impedance | 85Ω differential |
| Input power | +12V from PCIe slot |
| Output power | +3.3V @ 3A (RT8296AHZSP buck) |
| M.2 socket | UMAX 91302-42-067RDM (JLC C601195) |
| Gold fingers | Hard gold / ENIG, bevel, active x4 span only |
| Target module | M-key 2280 NVMe SSD; MT7916 compatible |

## Key Components

| Ref | Part | JLC/LCSC # |
|-----|------|------------|
| U1 | RT8296AHZSP 3A buck | C259730 |
| J2 | M.2 M-key 4.2mm socket | C601195 |
| L1 | 10uH power inductor | C3002639 |
| CIN1/2 | 10uF 50V 1206 X7R | C5449000 |
| COUT1/2 | 22uF 16V 0805 X5R | C76637 |

## Project Files

| File | Purpose |
|------|---------|
| docs/DESIGN.md | Electrical specification, pin map, power budget |
| docs/LAYOUT.md | Layout rules, stackup, DRC policy |
| docs/BOM.md | Bill of materials, power design, sourcing |
| docs/PRODUCTION.md | JLCPCB manufacturing plan |
| docs/OPEN_ITEMS.md | Single checklist of unfinished work before order |
| PROJECT_STRUCTURE.md | Root folders and files purpose, plus documentation maintenance rules |
| docs/PCIe_to_M2_REFERENCES.md | External datasheets, standards, sources |
| SPEC-PCIE-to-M.2.dxf | Mechanical board outline (DXF) |
| PCIe_to_M2.kicad_sch | Connected KiCad schematic; ERC-clean under project rules |
| PCIe_to_M2.kicad_pcb | KiCad PCB layout |
| PCIe_to_M2.kicad_pro | KiCad project settings |
