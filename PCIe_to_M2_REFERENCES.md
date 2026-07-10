# PCIe to M.2 Reference Matrix

This document records external references used by the requirements, component, power, and production-readiness documents.

These references are evidence for engineering direction, not automatic approval for production. Final fabrication still requires the selected connector drawing, JLCPCB checks, complete schematic review, DRC/ERC, and physical prototype testing.

## 1. Mechanical And Connector References

| Topic | Reference | What It Supports | How To Use It |
| --- | --- | --- | --- |
| M.2 socket part | TE Connectivity `1-2199230-5` product page: https://www.te.com/en/product-1-2199230-5.html | Candidate M-key socket identity and manufacturer source. | Use as the primary part identity reference; still cross-check the customer drawing before BOM lock. |
| M.2 socket sourcing | LCSC `C590854`: https://www.lcsc.com/product-detail/C590854.html | LCSC/JLC sourcing path for TE `1-2199230-5`. | Use for BOM/CPL availability checks, not as the only land-pattern authority. |
| M.2 socket footprint source | Local source package data: `datasheets/easyeda/C590854_components.json` | Generated the production-candidate KiCad footprint. | Treat as useful package data that must be checked against TE geometry. |
| JLC M.2 socket alternate | JLCPCB `C601195` / UMAX `91302-42-067RDM`: https://jlcpcb.com/partdetail/UMAX-91302_42067RDM/C601195 | JLC 4.2 mm / 67P / M-key socket candidate with EasyEDA library, SMT support, downloaded local EasyEDA data, matching current M-key missing-pad pattern, and downloaded drawing support. | Placed J2 candidate; still verify JLC BOM/CPL acceptance and insertion orientation before BOM lock. |
| JLC M.2 socket drawing | Local UMAX/JLC drawing: `datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf` | Confirms UMAX `91302-42-067RXX`, drawing `C-91302-42`, 4.2 mm height, 67 contacts, and key-ID option `M`. | Use with `PCIe_to_M2_JLC_M2_SOCKET_OVERLAY_AUDIT.md` before replacing or locking J2. |
| JLC M.2 socket paused lead | JLCPCB `C19188865` / SOFNG `PCIE-67P42H`: https://jlcpcb.com/partdetail/SOFNG-PCIE67P42H/C19188865 | JLC 4.2 mm / 67P / M-key socket candidate by page name, with downloaded local EasyEDA data. | Paused because downloaded footprint misses `12-19` instead of the current M-key gap `59-66`. |
| JLC M.2 socket screen | `PCIe_to_M2_JLC_M2_SOCKET_ALTERNATE_SCREEN.md` | Local ranking and required checks for JLC-native M.2 socket alternates. | Use before locking the placed J2 footprint. |
| JLC M.2 socket overlay audit | `PCIe_to_M2_JLC_M2_SOCKET_OVERLAY_AUDIT.md` | First geometry comparison of `C601195` and `C19188865` against current J2. | Use as the current authority for JLC-native M.2 socket candidate order. |
| M.2 connector drawing | Local supplemental PDF: `datasheets/te/TE_2199230_customer_drawing_sparkfun.pdf` | Secondary footprint geometry cross-check. | Use before replacing the review footprint with a production-locked footprint. |
| PCIe M.2 overview | PCI-SIG PCI Express M.2 overview: https://pcisig.com/specification-overview/pci-express-m2 | Confirms that PCIe over M.2 is the intended standards family. | Background reference; detailed pin mapping still comes from the local pin map and connector documentation. |
| M.2 pin descriptions | congatec AN43 M.2 pinout application note: https://www.congatec.com/fileadmin/user_upload/Documents/Application_Notes/AN43_M.2_Pinout_Descriptions_and_Reference_Designs.pdf | Useful public M.2 socket pinout explanation. | Use as a readable pinout reference, then verify against the final connector and module documents. |
| Carrier-card precedent | OCP PCIe M.2 Carrier Card: https://www.opencompute.org/documents/facebook-microsoft-pcie-m2-carrier-card | Reference for PCIe-to-M.2 carrier-card thinking. | Use as precedent, not as a copy source for this constrained DXF outline. |
| KiCad PCB-edge footprints | KiCad `Connector_PCBEdge` library: https://kicad.github.io/footprints/Connector_PCBEdge.html | Standard PCIe edge-footprint references including `BUS_PCIexpress_x4` and `BUS_PCIexpress_x8`. | Use for J1 mechanical and pad convention checks, then verify in Gerbers. |

## 2. Power References

| Topic | Reference | What It Supports | How To Use It |
| --- | --- | --- | --- |
| Buck IC datasheet | Richtek RT8296A datasheet: https://www.richtek.com/assets/product_file/RT8296A/DS8296A-07.pdf | RT8296A is a 3 A synchronous step-down converter family with required external compensation and passives. | Primary source for pinout, compensation, layout, current limit, thermal, and value calculations. |
| Buck IC local datasheet copy | `datasheets/richtek/RT8296A_DS8296A-07.pdf` | Local copy of the official Richtek RT8296A datasheet used for first-pass calculations. | Use for offline review and schematic-value checks. |
| Buck EVB | Richtek RT8296AHZSP evaluation board: https://www.richtek.com/m/Design%20Support/Reference%20Design/UG8296AHZSP?sc_lang=en | Richtek's 12 V to 3.3 V / 3 A example direction. | Use as a starting point for first-prototype values; still recalculate for our layout and parts. |
| Buck BOM candidates | `PCIe_to_M2_BOM_CANDIDATES.md` and `bom/PCIe_to_M2_first_pass_bom_candidates.csv` | First-pass RT8296A part candidates for schematic/layout work. | Use for footprint replacement and BOM-upload preparation; not final ordering authority. |
| JLC-first sourcing audit | `PCIe_to_M2_JLC_SOURCING_AUDIT.md` and `bom/PCIe_to_M2_jlc_sourcing_audit.csv` | JLC/LCSC-preferred sourcing policy and exception tracking. | Use before locking any part that can affect assembly. |
| JLC/EasyEDA local library data audit | `PCIe_to_M2_JLC_LIBRARY_DATA_AUDIT.md` | Local downloaded EasyEDA data for J2 socket and buck candidates. | Use as the local evidence source before footprint overlay or regulator replacement. |
| JLC buck alternate screen | `PCIe_to_M2_JLC_BUCK_ALTERNATE_SCREEN.md` | First-pass ranking of JLC-native buck options against RT8296A. | Use before spending footprint time on lower-priority buck alternatives. |
| Buck IC sourcing candidate | DigiKey `RT8296AHZSP`: https://www.digikey.ca/en/products/detail/richtek-usa-inc/RT8296AHZSP/6676721 | Independent sourcing path for the RT8296A buck IC. | JLC assembly source is still open; use only as a sourcing candidate. |
| JLC buck alternate | JLCPCB `C211632` / Axelite `AX3484ESA`: https://jlcpcb.com/partdetail/AxeliteTech-AX3484ESA/C211632 | JLC-native 3 A / 23 V-class buck option with downloaded local EasyEDA data. | First practical JLC-native buck to compare against RT8296A. |
| JLC buck alternate | JLCPCB `C248609` / Fitipower `FR8209SPCTR`: https://jlcpcb.com/partdetail/245222-FR8209SPCTR/C248609 | JLC-native 3 A / 23 V-class buck option with downloaded local EasyEDA data. | Compare after AX3484; likely needs a different external-value check. |
| JLC buck alternate | JLCPCB `C6306034` / MPS `MP2307DN-LF-P`: https://jlcpcb.com/partdetail/7253335-MP2307DN_LFP/C6306034 | MP2307-family 3 A / 23 V-class buck option with downloaded local EasyEDA data. | Use as MP2307-family data candidate if this path remains attractive. |
| JLC buck alternate | JLCPCB `C3040883` / MPS `MP2307DN-Z`: https://jlcpcb.com/partdetail/Monolithic_PowerSystems-MP2307DNZ/C3040883 | JLC page-level 3 A / 23 V-class buck lead. | Do not footprint-lock from this C-number alone; the EasyEDA download tool did not find it in this pass. |
| JLC buck alternate | JLCPCB `C207641` / Silergy `SY8253AIC`: https://jlcpcb.com/partdetail/SilergyCorp-SY8253AIC/C207641 | JLC-native 3 A / 23 V-class buck option with downloaded local EasyEDA data. | Lower priority because TSOT-23-8 is less comfortable thermally. |
| Preferred buck inductor candidate | JLCPCB `C3002639`: https://jlcpcb.com/partdetail/Cenker-CKST0603_10uHM/C3002639 | Compact 10 uH inductor candidate for the RT8296A power stage. | Verify footprint, height, current, DCR, and assembly class before locking. |
| Alternate buck inductor candidate | JLCPCB `C2041441`: https://jlcpcb.com/partdetail/BOURNS-SRP7050TA100M/C2041441 | Higher-quality 10 uH inductor alternate. | Use if cost/availability/layout are acceptable. |
| Buck input capacitor candidate | LCSC `C5449000`: https://www.lcsc.com/product-detail/C5449000.html | `10 uF 50 V X7R 1206` input capacitor candidate. | Verify DC-bias derating and stock during BOM upload. |
| Buck output capacitor candidate | LCSC `C129302`: https://www.lcsc.com/product-detail/C129302.html | `22 uF 16 V X5R 0805` output capacitor candidate. | Verify effective capacitance and transient margin. |
| M.2 MT7916-class module power | AsiaRF AW7916-AED M.2 AE-key module page: https://asiarf.com/product/wi-fi-6e-m-2-ae-key-module-mt7916-aw7916-aed/ | Public M.2 MT7916-family reference: max power about 9 W, 3.3 V supply, 3 A recommended, 2.5 A minimum. | Use as power-class evidence only; it is AE-key, not the user-confirmed M-key card. |
| Earlier MT7916 mini PCIe-class module power | AsiaRF / AW7916 module manual mirror: https://device.report/manual/10551674 | Conservative module-level power evidence from a different form factor. | Keep as a warning that exact module data matters; do not use it as the primary target requirement. |
| Power budget summary | Local document: `PCIe_to_M2_POWER_BUDGET.md` | Current calculation and interpretation for the 3 A rail. | Use as the local authority for rail-sizing discussion until the exact user card datasheet is available. |

## 3. Manufacturing References

| Topic | Reference | What It Supports | How To Use It |
| --- | --- | --- | --- |
| JLCPCB PCB capability | https://jlcpcb.com/capabilities/pcb-capabilities | Layer count, controlled impedance, surface finish, and manufacturability checks. | Recheck before order because capabilities and limits can change. |
| JLCPCB assembly capability | https://jlcpcb.com/capabilities/pcb-assembly-capabilities | Whether PCBA can assemble the selected connector, buck, and passives. | Use during BOM upload and assembly-class decision. |
| JLCPCB gold fingers | https://jlcpcb.com/help/article/jlcpcb-gold-fingers | ENIG/gold-finger and bevel/chamfer order requirements. | Use when writing final fabrication notes for active x4 fingers only. |
| JLCPCB hard gold overview | https://jlcpcb.com/blog/hard-gold-pcb-finish | Difference between hard gold and ENIG for repeated insertion contacts. | Use to choose prototype vs repeated-insertion edge finish, not as a substitute for order-page capability confirmation. |

## 4. Current Interpretation

- The board remains a full PCIe Gen3 x4 to M-key design.
- The RT8296AHZSP / 3 A direction is a reasonable first-prototype power design for the intended M.2 MT7916 direction, but not a large-margin universal rail.
- The user-confirmed M-key MT7916 module is a compatibility target, but production confidence depends on exact card pinout, non-PCIe signal needs, retention, startup, full-load current, and thermal behavior.
- References that come from module manuals or mirrors are evidence for risk sizing, not a replacement for the exact module datasheet.
- J1 is conditionally acceptable as x8-mechanical / x4-active by local KiCad geometry, but final JLCPCB/JLC acceptance depends on Gerber/JLCDFM review, gold-finger/chamfer notes, and the board-size/chamfer rule.
- J2 production sourcing now favors the placed `C601195` footprint over the `C590854` fallback, but JLC BOM/CPL acceptance still needs to be performed.
