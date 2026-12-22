# Route A regression review

Use this procedure for a PCB, schematic, panel generator, BOM/CPL, footprint, export tool or manufacturing change. The reviewed artwork baseline is GitHub main `d1e590ed063aa303d9c8834e22cf1e2c8f5c72be`. The owner confirmed review on 2026-12-22. The prior artwork baseline was `0e68818`. The refreshed native ZIP SHA-256 is `e7855de6180cece34b6360828d7eb40b4935fa6105a386acb46476a67a79b89e`. Its normalized fingerprints match the previously uploaded and reviewed ZIP recorded in [the routing review](../STAIRCASE_REVIEW.md). [Evidence and measurements](../ENGINEERING_AUDIT.md) include the original fault, intermediate warning and corrected artwork. [Order blockers](../OPEN_GAPS.md) still apply.

## 1. Prepare an independent build

Record the remote branch, full commit, clean status, tool versions and reviewer. Use a separate worktree and close any editor syncing the same project before file edits. Run all checks in [AGENTS.md](../../AGENTS.md) and the existing [CI audit list](../../.github/workflows/repo-gates-eprj3.yml). CI runs the source taper check in `audit_jlc_dfm_constraints.py`. The ZIP and online checks below run locally.

1. In an isolated copy, use EasyEDA Pro 4.1.128 or a separately reviewed later version. Rebuild single-board copper after changes affecting pours. Check persisted geometry after save. Run `python3 tools/lceda_verify.py` on the single board. Require zero schematic errors and warnings and completed PCB state passed with zero violations and failed items. Preserve logs and destroy headless sessions even on failure.
2. Run `python3 tools/generate_panel.py` and `python3 tools/generate_jlc_bom_cpl.py`. Review generated diffs and run `python3 tools/audit_bom_cpl_drift.py`. Export a new native Gerber ZIP from a copy of `fabrication/panel_top_edge/PCIe_to_M2_panel.eprj3`. **Never refill panel copper.** Keep the raw export unchanged. Use the BOM and CPL preview CSVs from `bom/jlc_preview_current/`.
3. Run the following from the repository root with Python 3.12. Replace `preview.zip` with the actual path. An isolated Python environment with the same pinned packages also works.

```sh
uv run --no-project --with gerbonara==1.6.3 --with shapely==2.2.0 python tools/check_route_a_preview.py preview.zip
uv run --no-project --with gerbonara==1.6.3 --with shapely==2.2.0 python tools/test_route_a_preview.py preview.zip
```

The first command compares [reviewed fingerprints](route_a_review.json) for two sources, two placement inputs, 16 rendered Gerber layers and three drill programs. It also measures the features below. The ZIP SHA-256 identifies one upload. Repeat exports can change timestamps, unused apertures and D-codes. The comparison uses ordered metric drawing primitives rounded to six decimals, and drill text without the client timestamp. It excludes the flying-probe JSON and order note. It cannot prove export provenance, net connectivity, impedance or factory acceptance. Always regenerate from the recorded revision.

The second command requires a matching control, then checks that temporary mutations to the taper, NPTH location, paste layer, A12 spoke and PCB source fail for the intended reasons. Never upload these test files. If a native format changes, inspect and update the test fixtures separately.

## 2. Compare local and domestic online evidence

Start at [JLC China](https://www.jlc.com/), follow DFM, upload the exact checked ZIP and execute PCB DFM. Inspect each layer and row, including units, displayed rounding, result truncation and rule descriptions. Save screenshots showing the selected layer, counts and object. An empty or still-loading result is not a pass.

| Check | Reviewed observations and response |
| --- | --- |
| Outline and strip | Local 99.300 × 70.250 mm, four copper layers, gold fingers, 165 unique holes. Confirm slots, fiducials, tooling and J1 key. No trace-to-edge dangers or silk-to-hole findings. Verify order dimensions separately. |
| Drill classification | 23 NPTH × four layers give 92 zero rings. Check all centers and diameters against the drill program. Minimum plated ring 0.150 mm on each layer. The 141 vias are included in 142 PTH. Do not add pads or drill J1 fingers. |
| J2 fixture | Compare all seven gaps to the [pin table](../ENGINEERING_AUDIT.md) and UMAX C-91302-42 Rev C sheet 2. Keep H6/H7 unplated. Require CAM review of these and the 92 flags. A matching count alone cannot establish identity. |
| DACT1 | Cathode right, DAS_DSS#, tip Y −25.360 mm. Require at least 0.160 mm locally and a good top mask result. The reviewed preview displayed 0 dangers, 68 warnings and 17 good results across both masks. Inspect new warnings individually. |
| A12 | The entire historical 0.250 mm tie must remain covered. Also run the reference continuity and native connection checks. RF performance requires hardware verification. |
| Assembly | Upload both CSVs under SMT DFM, check each designator and C-number, save the match and execute the analysis after models load. Expect 21 Top parts, 14 codes, U1 270° dot upper left, J2 90° pin 1 lower left, DACT1 180° cathode right. Investigate unmatched rows including headers, paste alignment and all danger/warning rows. Baseline has one good collision and 44 good spacing results. |

Check every other category against the prior run. Retain actual status for warnings, including tight body envelopes. Review the [order checklist](JLC_ORDER_CHECKLIST.md) separately, especially ENIG, stackup and layer mapping. A default DFM finish or simulated overlay cannot close the order or CAM gates. Do not order, pay, substitute parts or restore CP.

## 3. Handle changes without hiding regressions

Any nonzero exit blocks reuse of the prior evidence. Missing tools, files, browser access or hardware are NOT_AVAILABLE or SKIPPED. Record the failed step. A changed fingerprint requires investigation even when a targeted measurement passes. Compare both exports and inspect the modified layers against the source diff. Fix unintended changes, rebuild and repeat all affected checks.

For an intentional change, append `--candidate` to the first command to print proposed fingerprints. The command still checks the old baseline and never writes it. Keep the old evidence until the new design is independently reviewed. Record the old and new dimensions, source revision, upload and CSV hashes, native logs, screenshots, remaining risks and reviewer decision. Obtain owner confirmation for non-obvious trade-offs. Update only justified entries after review and rerun both commands. Never automatically accept a new baseline from CI or an unreviewed export.
