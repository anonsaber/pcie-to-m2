# External Reference Matrix (`PCIe_to_M2`)

Authoritative external datasheets, standards, and fabrication references.

## 1. Mechanical & Connectors

| Topic | Source | Notes |
| --- | --- | --- |
| M.2 Socket `J2` | LCSC `C601195` / UMAX `91302-42-067RDM`: https://www.jlc-smt.com/lcsc/detail/C601195.html | `4.2 mm`, 67P, M-key. Drawing: `datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf`. |
| M.2 Geometry Cross-Check | TE `1-2199230-5` / LCSC `C590854`: https://www.lcsc.com/product-detail/C590854.html | Secondary reference: `datasheets/te/TE_2199230_customer_drawing_sparkfun.pdf`. |
| PCIe M.2 Spec & Pinout | https://pcisig.com/specification-overview/pci-express-m2 ; congatec AN43: https://www.congatec.com/fileadmin/user_upload/Documents/Application_Notes/AN43_M.2_Pinout_Descriptions_and_Reference_Designs.pdf | Public pinout and mechanical overview. |
| NVMe SSD Pinout Example | Viking Technology `PSFNP5xxxx5xxx`, M.2 2280 manual rev. C (2019-08-19), p. 22: https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/331/PSFNP5xxxx5xxx_C.pdf | Example device data, not a PCI-SIG specification. Linked only: the document restricts reproduction. |
| Carrier Precedent | OCP PCIe M.2: https://www.opencompute.org/documents/facebook-microsoft-pcie-m2-carrier-card | Precedent only, not a copy target. |
| KiCad Edge Footprints | https://kicad.github.io/footprints/Connector_PCBEdge.html | Standard PCIe PCB-edge footprint reference. |
| PCI-SIG CEM 5.1 / Fig. 5-3 | https://pcisig.com/PCIExpress/Specs/CEM/CardElectromechanical_5.1_1.0 ; public mirror: https://www.pedestrian.com.cn/_downloads/c39b0aace5fdb29356a8a917948fec41/PCIE_V2.0.pdf | Card-edge cross-section (`20° +/-5°`, `0.70 +/-0.05 mm` residual, `1.30 +/-0.25 mm` bevel depth, `0.50 mm × 45°` top-view corner chamfer). |

## 2. Power Delivery

| Topic | Source | Notes |
| --- | --- | --- |
| Buck IC `U1` | `datasheets/richtek/RT8296A_DS8296A-07.pdf` ; `C259730`: https://www.jlc-smt.com/lcsc/detail/C259730.html | `4.5–23 V`, `3 A`, `340 kHz`, `SOP-8-EP`. |
| Inductor `L1` | `C3002649` / `CKST0605-6.8uH/M`: https://www.jlc-smt.com/lcsc/detail/C3002649.html | `6.8 µH`, `5.0 A` / `7.0 A` Isat, `44 mΩ`; same land pattern as `CKST0603`. |
| Input / Output Caps | `CIN1/2` (`C5449000`: https://www.lcsc.com/product-detail/C5449000.html); `COUT1/2`, `C1/2` (`C76637`, TDK `22 µF 16V 0805 X5R`); `CBOOT1/CSS1/C3/C4` (`C282519`); `CCOMP1` (`C1613`: https://www.jlc-smt.com/lcsc/detail/C1613.html) | Verify DC bias and first-article ripple/drift. |
| Target Card Power Ref | AsiaRF AW7916-AED: https://asiarf.com/product/wi-fi-6e-m-2-ae-key-module-mt7916-aw7916-aed/ | `~9 W` max, `3 A` rec / `2.5 A` min (AE-key reference; user target is M-key 2280). |

## 3. JLCPCB Fabrication & SMT Capabilities

| Topic | Source | Notes |
| --- | --- | --- |
| PCB & SMT Capabilities | https://www.jlc.com/portal/vtechnology.html ; https://www.jlc-smt.com/vtechnology ; https://jlcpcb.com/capabilities/pcb-capabilities | Re-check before ordering; V-cut min `70 mm`, SMT mousebite rail `>= 5 mm`. |
| Gold-Finger Bevel & CAM Mask | https://www.jlc.com/portal/t6i10579.html ; https://www.jlc.com/portal/q7i23451.html | First article uses no thickness bevel (`2026-09-09` owner decision). |
| Copper-Free Mask Opening & FR-4 | https://www.jlc.com/portal/q7i34402.html ; https://www.jlc.com/portal/q1i54371.html ; https://www.jlc.com/portal/q7i42984.html | Copper-free opening exposes insulating FR-4 only (no plating); closes J1 dummy mask blocker. |
| Panelization & V-Cut Guides | https://www.jlc.com/portal/server_guide_4069.html ; https://www.jlc.com/portal/server_guide_40953.html | Process-rail orientation, gold-finger-outward, and depaneling rules. |
| Surface Finish Limit | https://www.jlc.com/portal/q6i182.html | No hard gold on standard rigid PCBs; ENIG `1 µin` soft gold only. |
| Order Portal, Library & Impedance | https://www.jlc.com/ ; https://www.jlc-smt.com/lcsc/index ; https://tools.jlc.com/jlcTools/index.html#/impedanceCalculatenew | Domestic order entry, SMT parts library, and impedance calculator. |
