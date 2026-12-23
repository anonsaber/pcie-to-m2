# 45-degree staircase routing experiment

Review against GitHub main `cb59dd5d007fffab76a022e1420a5512867367b1`. This is an experimental layout, pending independent review.

![L1 high-speed tracks and via locations, before and after](assets/routing/staircase.svg)

The comparison shows L1 bus centerlines at nominal width and nearby via locations. It omits pads, pours and unrelated tracks. L1 uses longer diagonal entries, nested PER turns and staggered exits toward J1. The inner 12 V corridor limits the PET2 entry. PET3 keeps a local length correction and a slightly offset launch to clear the fixed J1 return vias. L4 keeps PER0 clear of the edge notch. PER1 through PER3 shift by up to 0.24 mm and PET3 steps by 0.29 mm between the DAS_DSS# via and the far bend. Moving PER0 toward the notch instead failed native outline clearance and was rejected. Five pairs of semicircular returns are replaced with 45-degree bends and small inner-leg length corrections. No signal or ground via moved.

## Electrical and mechanical budget

P+N copper length in mm includes the original arcs and excludes via barrels. The skew column reports computed differences, not manufacturing accuracy.

| Pair | Main | Experiment | Change | Absolute skew (mm) |
| --- | ---: | ---: | ---: | ---: |
| REFCLK | 168.885062 | 164.666039 | −2.4982% | 0.000000053 |
| PET0 | 146.343986 | 137.827690 | −5.8194% | 0.000000011 |
| PET1 | 161.145137 | 153.624682 | −4.6669% | 0.000000110 |
| PET2 | 163.145705 | 158.589329 | −2.7928% | 0.000000272 |
| PET3 | 170.981967 | 171.955034 | +0.5691% | 0.000000280 |
| PER0 | 172.851868 | 164.357964 | −4.9140% | 0.000000078 |
| PER1 | 170.165525 | 163.678686 | −3.8121% | 0.000000027 |
| PER2 | 165.920532 | 161.382180 | −2.7353% | 0.000000063 |
| PER3 | 160.295363 | 158.682589 | −1.0061% | 0.000000149 |

- All 656 HS lines have 0.1575 mm width. The nominal coupled gap is 0.1524 mm. Minimum modeled P/N edge gaps are 0.15239895 mm on L1 and 0.15239900 mm on L4 before rounding to Gerber coordinate precision. The former L1 minimum was 0.14637535 mm. Local escape and tuning sections widen the gap.
- Inter-pair minimum line-edge spacing now exceeds the 0.25 mm target on L1 (0.15280037 to 0.25559980 mm) and L4 (0.17259988 to 0.25259988 mm). The baseline line-only minimum conservatively bounds the old minimum with arcs included. The candidate has zero HS arcs. All 701 bus and control segments meet the existing 0.1-degree angle tolerance.
- All 30 signal vias, 11 J1 return vias and remaining vias match the baseline. The final drill program contains all 11 J1 returns, including v12. An initial isolated save dropped the last via record despite clean DRC. That copy was rejected. Keep the final record delimiter and recheck the drill program after saves.
- Both top markings remain. All 21 SMDs and BOM/CPL CSVs are unchanged. RPEDET1 to J2 is 0.8000 mm and U1 to CBOOT1 is 0.4610 mm. U1 to CIN1 remains tight at 0.2828 mm. All 41 non-HS tapers were reconstructed in the original via/track frames and match the baseline.
- Four single-board fills were rebuilt with the original rules. Reference screening passes with the existing DAS_DSS# to PET3_N exception. Neither geometry nor DRC verifies 85 ohms, link margin or real-world skew.

## Independent reproduction

Run the audits in AGENTS.md and the CI workflow. Include these checks from the repository root.

```sh
git show cb59dd5:PCIe_to_M2_readonly_baseline/pcb/PCIe_to_M2.epcb2 > /tmp/cb59dd5.epcb2
python3 tools/audit_bus_experiment.py /tmp/cb59dd5.epcb2
python3 tools/audit_body_envelope.py --list-all
python3 tools/audit_routing_style_45deg.py
python3 tools/audit_reference_continuity.py
```

EasyEDA Pro 4.1.128 after reopening the isolated candidate reported zero schematic errors and warnings, PCB state passed with zero violations and zero failed items. Sessions were destroyed and hygiene rerun. Export Route A without panel refill using the [review procedure](production/DFM_REVIEW.md).

| Domestic JLC DFM preview | ZIP SHA-256 |
| --- | --- |
| [Main](assets/routing/main-dfm.png) | `c43814aac4c75aab132e40d0743723bdc6676e0047e79c5c5ce309486572fde6` |
| [Experiment](assets/routing/staircase-dfm.png) | `83f6db7eadb6269ab6ffd6aaad5ddadb93e196bcb08474e527ace1b4d074c8c1` |

**Historical fingerprint comparison.** The existing manifest already differs from freshly exported main on GTL, GTP, GTS and CustomLayer6. The experiment also differs on GBL and the PCB source hash. Comparing the two fresh exports directly, only GTL and GBL artwork changed. All three drill programs match. The owner reviewed this experiment and approved refreshing the production baseline after its merge. See the current [review procedure](production/DFM_REVIEW.md).

The domestic preview showed 36 [trace-spacing warnings](assets/routing/staircase-spacing.png), up from 28 on main and 26 on e97de35. All 19 top and 17 bottom warnings displayed 0.15 mm between two r6.20079 strokes. The viewer labels 0.15 mm as the good threshold but does not show enough precision to resolve the discrepancy. Keep these warnings open for CAM. Good trace-to-pour results rose from 119 to 123 and good PTH-to-line results from 27 to 29 versus main. Other displayed category counts were unchanged.

To independently check exported strokes, run the following with the newly exported ZIP.

```sh
uv run --no-project --with gerbonara==1.6.3 python tools/audit_bus_experiment.py /tmp/cb59dd5.epcb2 --gerber /path/to/route-a.zip
```

All 246 top and 410 bottom 0.1575 mm strokes matched source nets by endpoints. Minimum exported gaps between pairs measured 0.25560000 and 0.25260000 mm respectively. Within pairs they measured 0.15239662 and 0.15240000 mm. This check covers line strokes only. It cannot establish the cause of the online classifications or certify manufactured gaps.

The 92 NPTH and seven J2 fixture flags still require CAM disposition. [Matching](assets/routing/staircase-match.png) confirmed all 21 reference-to-part assignments plus an unmatched CSV header. [SMT DFM](assets/routing/staircase-smt.png) showed zero dangers and warnings, one good collision result and 44 good spacing results. Order settings, CAM approval and physical testing remain open.

## Warning localization for 8348147

The [36-row ledger](assets/routing/spacing-8348147.csv) covers the exact experiment ZIP above. The domestic viewer showed 19 top and 17 bottom spacing warnings, all between two r6.20079 strokes. The result lists were capped at 50 rows per layer. All 36 warnings were visible and counted against the summary. Every one displayed 0.15 mm in metric mode and 6 mil in inch mode. The [imperial legend](assets/routing/spacing-imperial.png) marks 6 mil as the start of the good range. Six mil equals 0.1524 mm, so the metric legend alone cannot resolve a boundary classification.

For each selected warning with automatic view fitting, read the cursor at the canvas center. The displayed coordinates are approximate. Match exported 0.1575 mm strokes to PCB line IDs by endpoints as in the Gerber check above. Rank the closest segment of each distinct high-speed net by distance to the cursor. In every row the first two nets were opposite legs of one pair. Each distance differed from half the nominal 0.3099 mm center pitch by at most 0.010 mm. The third distinct high-speed net was over 0.55 mm away. The ledger lists the nearest segments, not vendor-supplied IDs. Recomputing segment-to-segment distance minus width gives 0.15240000 mm at all 36 locations, distinct from the full-board diagonal minimum. This supports retaining the impedance geometry pending CAM confirmation. The internal comparison precision and the reason for the classification remain unknown.

### Fingerprint investigation

The historical control ZIP (SHA-256 `c3b35398696f45960cd9fda08391f03aef0df8551bbbde7bfd9ef77afa87be1d`) passed the reviewed control and five mutation checks against e4ce052. Its 19 artwork and drill fingerprints match the current manifest. Comparing its rendered primitives with the fresh cb59dd5 export explains the four inherited differences. Commit 79a5952 moved RPEDET1 by (−0.75, 0) mm and CBOOT1 by (−0.20, +0.20) mm in Gerber coordinates. Each translation accounts for 18 primitives on each of GTP, GTS and GTL and four on CustomLayer6. The only residual changes were four old and seven new GTL track segments at those two components. The manifest already records the newer PCB and CPL hashes alongside the older artwork.

Against fresh cb59dd5, the experiment changes only GTL and GBL artwork and the PCB source. At the time of this comparison the manifest check exited 1. After the owner confirmed review, a fresh export from merged main matched the reviewed candidate fingerprints and the manifest was refreshed. The current preview and mutation checks must be rerun against the refreshed baseline. The [five-item Route A gate](production/TOP_EDGE_PANEL_PLAN.md) and [order blockers](OPEN_GAPS.md) remain open.

### CAM review request

Please confirm the 6 mil coupled gaps in the attached ledger for the JLC04161H-3313 stackup and 85 ohm differential target. Identify any required geometry adjustment before production. Confirm that the 92 zero-ring indications correspond to the 23 intended unplated holes across four layers and that the seven J2 H6/H7 fixture-to-contact clearances are acceptable. Keep the fixture holes unplated. Please provide the production proof with panel and finished dimensions, tooling, fiducials, slot and gold-finger clearance, copper layer order and finish for approval before fabrication.
