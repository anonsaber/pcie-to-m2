# Bill of Materials (`PCIe_to_M2`)

Authoritative assembly BOM: **21 Top-side SMD designators**, **14 unique LCSC C-numbers** (7 Basic + 7 Extended), **0 Bottom-side parts**. `J1` (PCIe edge fingers) and `H3–H5` (standalone mechanical holes; `J2` locating holes are built into the `J2` footprint) are non-assembly PCB features (`standard structure PASS`). Generated snapshots live in `bom/jlc_preview_native/` via `tools/generate_jlc_bom_cpl.py`.

## 1. Complete Assembly BOM (21 Designators)

| Ref | Value / Description | Footprint (Authoritative) | LCSC # | Manufacturer | MPN | Library Tier |
| --- | --- | --- | --- | --- | --- | --- |
| `J2` | M.2 M-Key socket 4.2mm 67P | `Production:UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195` | `C601195` | UMAX | `91302-42-067RDM` | Extended |
| `U1` | RT8296AHZSP 3A sync buck | `Production:RT8296AHZSP_SOP8_EP_Option1_JLC_C259730` | `C259730` | Richtek | `RT8296AHZSP` | Extended |
| `L1` | 6.8uH 5.0A Irms 7.0A Isat | `Production:L_CKST0605_7p5x6p6_JLC_C3002649` | `C3002649` | CENKER | `CKST0605-6.8uH/M` | Extended |
| `CIN1` | 10uF 50V X7R 1206 | `Production:PCIE_M2_CIN1@20260916` | `C5449000` | CCTC | `TCC1206X7R106K500HT` | Extended |
| `CIN2` | 10uF 50V X7R 1206 | `Production:PCIE_M2_CIN2@20260916` | `C5449000` | CCTC | `TCC1206X7R106K500HT` | Extended |
| `COUT1` | 22uF 16V X5R 0805 | `Production:PCIE_M2_COUT1@20260916` | `C76637` | TDK | `C2012X5R1C226KT000E` | Extended |
| `COUT2` | 22uF 16V X5R 0805 | `Production:PCIE_M2_COUT2@20260916` | `C76637` | TDK | `C2012X5R1C226KT000E` | Extended |
| `C1` | 22uF 16V X5R 0805 | `Production:PCIE_M2_C1@20260916` | `C76637` | TDK | `C2012X5R1C226KT000E` | Extended |
| `C2` | 22uF 16V X5R 0805 | `Production:PCIE_M2_C2@20260916` | `C76637` | TDK | `C2012X5R1C226KT000E` | Extended |
| `CBOOT1` | 100nF 50V X7R 0603 | `Production:PCIE_M2_CBOOT1@20260916` | `C282519` | CCTC | `TCC0603X7R104K500CT` | Extended |
| `CSS1` | 100nF 50V X7R 0603 | `Production:PCIE_M2_CSS1@20260916` | `C282519` | CCTC | `TCC0603X7R104K500CT` | Extended |
| `C3` | 100nF 50V X7R 0603 | `Production:PCIE_M2_C3@20260916` | `C282519` | CCTC | `TCC0603X7R104K500CT` | Extended |
| `C4` | 100nF 50V X7R 0603 | `Production:PCIE_M2_C4@20260916` | `C282519` | CCTC | `TCC0603X7R104K500CT` | Extended |
| `CCOMP1` | 3.3nF 50V X7R 0603 | `Production:PCIE_M2_CCOMP1@20260916` | `C1613` | Samsung | `CL10B332KB8NNNC` | Basic |
| `RFB1` | 75k 1% 0603 | `Production:PCIE_M2_RFB1@20260916` | `C23242` | UNI-ROYAL | `0603WAF7502T5E` | Basic |
| `RFB2` | 24k 1% 0603 | `Production:PCIE_M2_RFB2@20260916` | `C23352` | UNI-ROYAL | `0603WAF2402T5E` | Basic |
| `RCOMP1` | 13k 1% 0603 | `Production:PCIE_M2_RCOMP1@20260916` | `C22797` | UNI-ROYAL | `0603WAF1302T5E` | Basic |
| `REN1` | 100k 1% 0603 | `Production:PCIE_M2_REN1@20260916` | `C25803` | UNI-ROYAL | `0603WAF1003T5E` | Basic |
| `RACT1` | 2.2k 0603 | `Production:PCIE_M2_RACT1@20260916` | `C4190` | UNI-ROYAL | `0603WAF2201T5E` | Basic |
| `RPEDET1` | 4.7k 0603 | `Production:PCIE_M2_RPEDET1@20260916` | `C23162` | UNI-ROYAL | `0603WAF4701T5E` | Basic |
| `DACT1` | Green LED 0603 | `Production:PCIE_M2_DACT1@20260916` | `C84267` | NationStar | `NCD0603G1` | Extended |

## 2. Orientation & Sourcing Rules
- **CPL Overrides**: `J2 = 90°`, `DACT1 = 180°` (cathode aligned to `DAS_DSS#`), `U1 = 270°` in JLC CPL (`0°` in `PCIe_to_M2.epcb2`; verified via online pin-1 overlay).
- **No Unapproved Substitutions**: Temporary stockouts (`C3002649`, `C76637`, `C601195`) do not trigger part swaps (owner directive `2026-12-12`).
- **Catalog Verification**: See `docs/production/JLC_CN_EVIDENCE.md` (audited by `tools/audit_documented_bom.py`).
