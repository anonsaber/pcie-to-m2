# PCIe to M.2 Reference Matrix

External datasheets, standards, and manufacturing references.

## 1. Mechanical & Connector References

| Topic | Reference | Notes |
| --- | --- | --- |
| M.2 socket J2 | JLCPCB `C601195` / UMAX `91302-42-067RDM`: https://jlcpcb.com/partdetail/UMAX-91302_42067RDM/C601195 | Placed on PCB; 4.2mm, 67P, M-key. Verify JLC BOM/CPL acceptance before lock. |
| M.2 socket drawing | `datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf` | Confirms UMAX 91302-42, 4.2mm, 67 contact, key-ID M. |
| M.2 socket geometry ref | TE `1-2199230-5` / LCSC `C590854`: https://www.lcsc.com/product-detail/C590854.html | Original geometry reference only. |
| M.2 TE drawing | `datasheets/te/TE_2199230_customer_drawing_sparkfun.pdf` | Secondary cross-check. |
| PCIe M.2 standard | https://pcisig.com/specification-overview/pci-express-m2 | Standards overview. |
| M.2 pin descriptions | congatec AN43: https://www.congatec.com/fileadmin/user_upload/Documents/Application_Notes/AN43_M.2_Pinout_Descriptions_and_Reference_Designs.pdf | Public pinout reference. |
| Carrier-card precedent | OCP PCIe M.2: https://www.opencompute.org/documents/facebook-microsoft-pcie-m2-carrier-card | Precedent only, not a copy target. |
| KiCad PCB-edge lib | https://kicad.github.io/footprints/Connector_PCBEdge.html | Standard PCIe edge footprint reference. |

## 2. Power References

| Topic | Reference | Notes |
| --- | --- | --- |
| Buck IC datasheet | `datasheets/richtek/RT8296A_DS8296A-07.pdf` | Richtek primary source for pinout, 3.3 V reference values, layout, and thermal behavior. |
| Buck IC JLCPCB | `C259730`: https://jlcpcb.com/partdetail/RichtekTech-RT8296AHZSP/C259730 | Selected in-stock U1 after live BOM preview. |
| Inductor L1 | `C3002639` / CKST0603-10uH/M: https://jlcpcb.com/partdetail/Cenker-CKST0603_10uHM/C3002639 | 10uH, 4A/5A, 68mΩ. |
| Input caps CIN1/2 | `C5449000` / 10uF 50V 1206 X7R: https://www.lcsc.com/product-detail/C5449000.html | Verify DC bias. |
| Output caps COUT1/2 | `C76637` / TDK 22uF 16V 0805 X5R | Live JLC Standard-PCBA preview accepted; verify effective capacitance. |
| Bootstrap cap | `C282519` / CCTC 100nF 50V 0603 X7R | `CBOOT1`; follows the RT8296A 3.3 V application circuit. |
| Soft-start cap | `C282519` / CCTC 100nF 50V 0603 X7R | `CSS1`; live JLC Standard-PCBA preview accepted. |
| Compensation cap | `C1613` / 3.3nF 50V 0603 X7R: https://jlcpcb.com/partdetail/1965-CL10B332KB8NNNC/C1613 | `CCOMP1`. |
| MT7916 power ref | AsiaRF AW7916-AED: https://asiarf.com/product/wi-fi-6e-m-2-ae-key-module-mt7916-aw7916-aed/ | ~9W max, 3A recommended, 2.5A min. AE-key reference, not user-confirmed M-key card. |

## 3. Manufacturing References

| Topic | Reference | Notes |
| --- | --- | --- |
| JLCPCB PCB capability | https://jlcpcb.com/capabilities/pcb-capabilities | Recheck before order. |
| JLCPCB assembly | https://jlcpcb.com/capabilities/pcb-assembly-capabilities | PCBA class check. |
| JLCPCB gold fingers | https://jlcpcb.com/help/article/jlcpcb-gold-fingers | ENIG/bevel requirements. |
| JLCPCB hard gold | https://jlcpcb.com/blog/hard-gold-pcb-finish | Hard gold vs ENIG comparison. |

## 4. Current Interpretation

- Full PCIe Gen3 x4 to M-key design.
- RT8296AHZSP / C259730 / 3A is a reasonable first-prototype power design for the intended MT7916 direction, but not a universal rail.
- MT7916 module is a compatibility target; production confidence depends on exact card pinout and thermal behavior.
- J1 is x8-mechanical / x4-active; JLCPCB acceptance depends on Gerber/JLCDFM review and board-size/chamfer rule.
- J2 uses C601195; JLC BOM/CPL acceptance still needs verification.
