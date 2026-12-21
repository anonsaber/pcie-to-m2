# PCIe-to-M.2 Engineering Audit — In Progress

Baseline: commit `919ebd88ba3a25cfeb643b0369284d80e69e1a91` on `audit/engineering-review`. This is an audit record, not a manufacturing release or PCI-SIG compliance certification. Formal applicable PCIe and M.2 specification text was not available for this review; public secondary sources do not replace it.

## Findings requiring closure

1. **PERST# and local power sequencing — OPEN.** J1.A11 connects directly to J2.50, while the SSD's 3.3 V is generated locally from slot 12 V by U1. The design has no power-good-qualified reset. The RT8296A data sheet, DS8296A-08, February 2018, p. 5, specifies 13.5 ms typical soft start for the fitted 100 nF, not a maximum guaranteed SSD-ready time. Host reset release, reference clock stability, SSD input threshold and local rail must be measured together over applicable startup, brownout and reset conditions. A timing violation is not established without those conditions, but compliance cannot be assumed.
2. **CLKREQ# operating assumption — OPEN.** J2.52 is tied to GND. Congatec AN43 rev. 1.0, 2020-01-28, p. 12, identifies Socket 3 pin 52 as CLKREQ# or NC; it is not a ground pin. The schematic documents an intentional tie-down, but tying the SSD's request signal low does not itself guarantee the upstream host supplies a continuously active reference clock. Verify host clock behavior, SSD pin characteristics, low-power state and wake behavior. No hardware modification is prescribed here.
3. **AC coupling — OPEN.** No series capacitors appear on the adapter's eight data pairs. The host transmitter and the SSD transmitter must each supply the appropriate coupling in the full channel. Congatec AN43 p. 7 describes this arrangement for its Socket 1 reference design; that is supporting precedent, not evidence that every Socket 3 host/SSD combination satisfies the requirement. Confirm the selected host and SSD and applicable specification.
4. **3 A load, transient and thermal margin — OPEN.** The current average model gives approximately 3.754 A peak for 3 A output at 12.96 V with 5.44 µH and 300 kHz, only 0.046 A below the IC's 3.8 A minimum current limit, whose data-sheet test conditions apply. This estimate is not a guaranteed worst-case limit or hardware measurement. Effective capacitance, regulator transient response, connector current sharing, temperature and actual SSD load remain to be verified. 3 A is a target, not a demonstrated rating.
5. **NVMe-specific physical and functional validation — OPEN.** The existing release checklist calls for an MT7916 Wi-Fi device. It does not demonstrate M-key 2280 NVMe compatibility. The 2280 adapter model is outside this repository and its fit is not verified. Add a suitable NVMe SSD, host, bracket and measured link/power/reset test to the first-article plan before claiming support.
6. **Manufacturing — BLOCKED.** Route A remains 1/5 complete in `docs/production/TOP_EDGE_PANEL_PLAN.md`; final CAM proof, panel and SMT placement previews remain open. Existing soft-gold and no-bevel decisions are first-article deviations, not proof of CEM mechanical compliance.

## Pin and net matrix

EasyEDA JLCEDA schematic netlist was compared with PCB pad net assignments for all 27 schematic components and 183 symbol pins; no net-name differences were observed. This establishes assignment parity for the extracted pins, not copper continuity, manufacturing output correctness, or interface compliance. The PCB DRC separately checks its configured connectivity rules.

| Function | J1 edge | Circuit / net | J2 M-key |
| --- | --- | --- | --- |
| Host TX lane 0 P/N | B14/B15 | PET0_P/N, direct | 49/47 |
| Host TX lane 1 P/N | B19/B20 | PET1_P/N, direct | 37/35 |
| Host TX lane 2 P/N | B23/B24 | PET2_P/N, direct | 25/23 |
| Host TX lane 3 P/N | B27/B28 | PET3_P/N, direct | 13/11 |
| Host RX lane 0 P/N | A16/A17 | PER0_P/N, direct | 43/41 |
| Host RX lane 1 P/N | A21/A22 | PER1_P/N, direct | 31/29 |
| Host RX lane 2 P/N | A25/A26 | PER2_P/N, direct | 19/17 |
| Host RX lane 3 P/N | A29/A30 | PER3_P/N, direct | 7/5 |
| Reference clock P/N | A13/A14 | REFCLK_P/N, direct | 55/53 |
| Reset | A11 | PERST#, direct | 50 |
| Wake | B11 | PEWAKE#, direct | 54 |
| Clock request | none | GND tie, no host CLKREQ# connection | 52 |
| Protocol detect | none | PEDET, RPEDET1 4.7 kΩ to local +3V3 | 69 |
| Activity | none | DAS_DSS# drives DACT1 via RACT1 2.2 kΩ to +3V3 | 10 |
| Presence | A1 and B31 | PRSNT# tied together | none |
| Supply | A2/A3/B1/B2/B3 | +12V → RT8296AHZSP buck → +3V3 | 2/4/12/14/16/18/70/72/74 |

J1 GND: A4/A12/A15/A18/A20/A23/A24/A27/A28/A31 and B4/B7/B13/B16/B18/B21/B22/B25/B26/B29/B32. J1 unconnected: A5–A10/A19/A32 and B5/B6/B8–B10/B12/B17/B30. In particular, host 3.3 V and 3.3 Vaux are not connected to the local rail.

J2 GND: 1/3/9/15/21/27/33/39/45/51/57/71/73/75, plus pin 52 as the deliberate CLKREQ# tie stated above. J2 unconnected: 6/8/20/22/24/26/28/30/32/34/36/38/40/42/44/46/48/56/58/67/68. Positions 59–66 are absent at the M-key notch. This list describes the design; whether each omission is suitable for a particular SSD and operating mode requires the applicable specification and device documentation.

## Evidence and limitations

- Existing local public reference: `datasheets/congatec/AN43_M.2_Pinout_Descriptions_and_Reference_Designs.pdf`, rev. 1.0, 2020-01-28, pp. 7, 12–14. [Publisher link](https://www.congatec.com/fileadmin/user_upload/Documents/Application_Notes/AN43_M.2_Pinout_Descriptions_and_Reference_Designs.pdf). Socket 1 coupling notes must not be represented as a Socket 3 compliance requirement.
- Existing local device data: `datasheets/richtek/RT8296A_DS8296A-08.pdf`, rev. 08, February 2018, pp. 2, 4–5 and 9; `datasheets/cenker/CENKER_CKST_series.pdf`, Ver. B3, 2022-04-09, p. 10.
- Secondary SSD example: [Viking Technology PSFNP5xxxx5xxx M.2 2280 manual, revision C, 2019-08-19](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/331/PSFNP5xxxx5xxx_C.pdf), p. 22, identifies pin 52 as CLKREQ#. This describes a specific SSD family and is not an M.2 specification. The file's copyright notice restricts reproduction; it is linked rather than copied into the repository.
- EasyEDA Pro 4.1.128 on an isolated copy: schematic 0 violations; PCB `checkDetailed` state `passed`, zero violations and zero failed rules. Results do not establish electrical function or signal integrity.
- The formal high-speed length audit reports 73.17–86.43 mm planar copper and 1–3 vias per conductor. The reference-plane screen has an explicitly accepted DAS_DSS#/PET3_N proximity. Geometry and nominal 85 Ω stackup do not constitute a full channel, eye or impedance measurement.

## Current panel online DFM screening & remediation (`fix/audit-dfm-silkscreen-and-review`)

On 2026-12-21, the panel generated from the baseline was exported with EasyEDA Pro 4.1.128 without a panel copper refill and uploaded for preview to the domestic JLC DFM service reached from `https://www.jlc.com/`. The exact temporary upload ZIP SHA-256 was `76e5028d9b5b79e5e961251cb3cfc5099c95c490a49b5e6781a79d257c1509e2`. It is a preview export, not an approved manufacturing package. The service recognized four copper layers, displayed panel dimensions rounded to 9.93 × 7.02 cm and detected gold fingers. The displayed surface finish was its default leaded HASL, not the required ENIG; this preview does not verify the order settings.

Independent Gerber and `.epcb2` analysis of the `2026-12-21` panel preview established:
- **Two 0.13 mm inner-layer trace-to-board-edge items (FIXED)**: Identified as `In1.Cu` (`L15`) `+12V` `0.800 mm` (`31.4961 mil`) segments `ie482` (`(51.750, -29.500) -> (59.000, -29.500)`) and `ie473` (`(59.000, -29.500) -> (61.000, -27.500)`) passing `0.2097 mm` / `0.2056 mm` from the `J1` x4/x8 key-notch arc centerline (`(60.150, -30.550)`, `R = 0.950 mm`), which equals `0.1347 mm` / `0.1306 mm` (`0.13 mm`) edge-to-edge against the `0.150 mm` (`5.90551 mil`) `GKO` outline stroke. Rerouted `ie468`/`ie482`/`ie473` (plus `ie482_b`/`ie473_b`) to `Y = -28.500 mm` clearing `ie315` (`GND` via `(52.500, -28.500)`), `ie545` (`REFCLK_P` via `(62.650, -30.350)`), and the key notch (`min In1/In2 LINE` distance to `BOARD_OUTLINE` centerline is now `0.2500 mm` at `ie471`, `0.1750 mm` to `0.15 mm` `GKO` stroke, `>= 0.500 mm` at the key-notch top), followed by `pcb_PrimitivePour.rebuildAllCopperRegions()` and `pcb_Document.save()`.
- **92 pad-annular-ring items (NPTH ATTRIBUTION SUPPORTED; FINAL CAM OPEN)**: Independent domestic JLC DFM preview of the panel regenerated from commit `0c322889171db3e358c6a019d83bdd257b0f578e` reports 23 items on each of four copper layers, all at 0 mm. On the inspected layer the object-size sequence is 15 × Ø0.50 mm, 1 × Ø1.10 mm, 1 × Ø1.60 mm, 4 × Ø2.00 mm and 2 × Ø3.40 mm; this exactly matches the 23 entries in the exported NPTH drill file. This supports the NPTH attribution but is not a coordinate-by-coordinate proof on all four layers. Do not add copper pads to NPTH holes. Final CAM classification remains open.
- **7 through-hole-to-SMD-pad items (PRIOR LOCAL ATTRIBUTION NOT CONFIRMED)**: The new online preview reports seven dangerous top-layer items at 0.92, 1.17, 1.22, 1.47, 1.58, 1.83 and 1.99 mm. The displayed round-object sizes are `r62.9921` and `r43.3071` mil (1.60 and 1.10 mm), paired with `rect61.0236x11.811` mil (1.55 × 0.30 mm). These dimensions match the H7/H6 NPTH locating-hole sizes and J2 contact-pad geometry, not the 0.30/0.40 mm drills of `ie455`, `ie325`, `ie1052`, `ie313`, `ie335` or `ie420`. The previous claim that those seven vias are the seven DFM items was unsupported and is withdrawn. Verify individual coordinates and fixture/manufacturing disposition; do not add pads to NPTH or alter J2 without approval.
- **1 exposed-track item (PRIOR LOCAL ATTRIBUTION NOT CONFIRMED)**: The online preview shows one dangerous top-solder-mask item at 0.02 mm between `surface` and `i274x.RoundRect.d13`, with a danger threshold below 0.08 mm. It does not identify the source net or `ie353`. The local observation that `ie353` crosses the J2.2 mask opening is not sufficient to prove it is this specific DFM item. Retain as open until the selected online geometry is mapped to the source and its soldering/CAM implications are assessed.
- **`j1gnd_tie_1` removal**: `j1gnd_tie_1` (`B.Cu` `(61.65, -32.45) -> (61.65, -29.45)`) was dropped by `lceda-pro` during copper rebuild + save in `32aad93`. `Gerber_BottomLayer.GBL` confirms `J1.A12` remains DC-connected to `B.Cu` `GND` pour `ie1068` via `0.500 mm` thermal relief spokes; high-speed return-path equivalence vs `j1gnd_tie_1` is not established by DRC=0 alone.
- **22 silk-to-hole & 9 SMT component-over-silkscreen items (CLEARED IN AUDITOR PREVIEW)**: Confirmed cleared in the `15b0a61` preview after hiding the 21 PCB-level `Designator` text `ATTR`s (`valueVisible=false`), while preserving polarity/pin-1 silkscreen marks (`DACT1` `ie214`, `ie215`, `U1` `ie2`/`ie3`) and `TopAssemblyLayer.GTA`/BOM/CPL traceability.
- **BOM unmatched item**: Confirmed to be the CSV header row (`Comment,Designator,Footprint,...`) in `bom/jlc_preview_current/PCIe_to_M2_current_jlc_bom_preview.csv`; all 21 actual assembly references and 14 C-numbers matched.

Independent preview of commit `0c32288` was performed on 2026-12-21 with generated ZIP SHA-256 `5f60cd190ea9c324015dc8970ee8c88d82aecb209d0e210e0f393fb94076a520`, BOM SHA-256 `5f93dad2c7cb028d5de2ffd73d8d1184195e312e501367b3adde6bd70128c02d`, and CPL SHA-256 `cf7c5133e575d66422ccf2c8cbc7b1cff8ee28370d05068d9cf3063fc97a9195`. The BOM/CPL matcher listed 21 matched actual references plus one unmatched CSV header; component-over-silkscreen warnings were zero. See [NPTH DFM](assets/dfm/review_0c_npth.png), [seven DFM items](assets/dfm/review_0c_seven.png), [exposed-track DFM](assets/dfm/review_0c_exposed.png), [SMT matching](assets/dfm/review_0c_bom_match.png) and [SMT DFM](assets/dfm/review_0c_smt.png). Matching does not establish every physical pin-1 overlay. The preview used the DFM site's default leaded HASL, not the required ENIG; order-side placement/orientation overlay and CAM production-proof confirmation remain **OPEN** (`docs/OPEN_GAPS.md` §1). No order was submitted.
