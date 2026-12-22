# 45-degree staircase routing experiment

Review against GitHub main `cb59dd5d007fffab76a022e1420a5512867367b1`. This is an experimental layout, pending independent review.

![L1 high-speed tracks and via locations, before and after](assets/routing/staircase.svg)

The comparison shows L1 bus centerlines at nominal width and nearby via locations. It omits pads, pours and unrelated tracks. L1 uses longer diagonal entries, nested PER turns and staggered exits toward J1. The inner 12 V corridor limits the PET2 entry. PET3 keeps a local length correction and a slightly offset launch to clear the fixed J1 return vias. L4 retains the existing lines. Five pairs of semicircular returns are replaced with 45-degree bends and small inner-leg length corrections. No signal or ground via moved.

## Electrical and mechanical budget

P+N copper length in mm includes the original arcs and excludes via barrels. The skew column reports computed differences, not manufacturing accuracy.

| Pair | Main | Experiment | Change | Absolute skew (mm) |
| --- | ---: | ---: | ---: | ---: |
| REFCLK | 168.885062 | 164.666039 | −2.4982% | 0.000000053 |
| PET0 | 146.343986 | 137.827690 | −5.8194% | 0.000000011 |
| PET1 | 161.145137 | 153.624682 | −4.6669% | 0.000000110 |
| PET2 | 163.145705 | 158.589329 | −2.7928% | 0.000000272 |
| PET3 | 170.981967 | 171.474546 | +0.2881% | 0.000000280 |
| PER0 | 172.851868 | 164.357964 | −4.9140% | 0.000000078 |
| PER1 | 170.165525 | 163.546138 | −3.8900% | 0.000000027 |
| PER2 | 165.920532 | 161.117083 | −2.8950% | 0.000000063 |
| PER3 | 160.295363 | 158.268542 | −1.2644% | 0.000000149 |

- All 648 HS lines have 0.1575 mm width. The nominal coupled gap is 0.1524 mm. Minimum modeled P/N edge gaps are 0.15239895 mm on L1 and 0.15239900 mm on L4 before rounding to Gerber coordinate precision. The former L1 minimum was 0.14637535 mm. Local escape and tuning sections widen the gap.
- Inter-pair minimum line-edge spacing is unchanged on L1 (0.15280037 mm) and L4 (0.17259988 mm). The baseline line-only minimum conservatively bounds the old minimum with arcs included. The candidate has zero HS arcs. All 693 bus and control segments meet the existing 0.1-degree angle tolerance.
- All 30 signal vias, 11 J1 return vias and remaining vias match the baseline. The final drill program contains all 11 J1 returns, including v12. An initial isolated save dropped the last via record despite clean DRC. That copy was rejected. Keep the final record delimiter and recheck the drill program after saves.
- Both top markings remain. All 21 SMDs and BOM/CPL CSVs are unchanged. RPEDET1 to J2 is 0.8000 mm and U1 to CBOOT1 is 0.4610 mm. U1 to CIN1 remains tight at 0.2828 mm. All 41 non-HS tapers were reconstructed in the original via/track frames and match the baseline.
- Four single-board fills were rebuilt with the original rules. Reference screening passes with the existing DAS_DSS# to PET3_N exception. Neither geometry nor DRC verifies 85 ohms, link margin or real-world skew.

## Independent reproduction

Run the audits in AGENTS.md and the CI workflow. Include these checks from the repository root.

```sh
git show cb59dd5:PCIe_to_M2/pcb/PCIe_to_M2.epcb2 > /tmp/cb59dd5.epcb2
python3 tools/audit_bus_experiment.py /tmp/cb59dd5.epcb2
python3 tools/audit_body_envelope.py --list-all
python3 tools/audit_routing_style_45deg.py
python3 tools/audit_reference_continuity.py
```

EasyEDA Pro 4.1.128 after reopening the isolated candidate reported zero schematic errors and warnings, PCB state passed with zero violations and zero failed items. Sessions were destroyed and hygiene rerun. Export Route A without panel refill using the [review procedure](production/DFM_REVIEW.md).

| Domestic JLC DFM preview | ZIP SHA-256 |
| --- | --- |
| [Main](assets/routing/main-dfm.png) | `c43814aac4c75aab132e40d0743723bdc6676e0047e79c5c5ce309486572fde6` |
| [Experiment](assets/routing/staircase-dfm.png) | `61e1f1116819ff1392fe19401514d36ed8bce41e37f56990abe0283a4f0083bb` |

**Stored fingerprint check requires review.** The existing manifest already differs from freshly exported main on GTL, GTP, GTS and CustomLayer6. The experiment also differs on GBL and the PCB source hash. Comparing the two fresh exports directly, only GTL and GBL artwork changed. All three drill programs match. Do not refresh the stored production baseline from this experiment.

The domestic preview showed 28 to 26 trace-spacing warnings and 119 to 124 good trace-to-pour results. Other displayed category counts were unchanged. The 92 NPTH and seven J2 fixture flags still require CAM disposition. [Matching](assets/routing/staircase-match.png) confirmed all 21 reference-to-part assignments plus an unmatched CSV header. [SMT DFM](assets/routing/staircase-smt.png) showed zero dangers and warnings, one good collision result and 44 good spacing results. Order settings, CAM approval and physical testing remain open.
