# Open Gaps & Release Gates

Single active checklist distinguishing **First-Article Order Blockers** from **Post-First-Article Production Release Gates**.

**Status discipline**: Status may change only with verifiable evidence, explicit owner sign-off, or a recorded failure. Unverified items stay open/blocked and **must not be downgraded** to vague "advisory" or "non-blocking" notes. Post-first-article tests do not block ordering only because hardware must exist first; they remain mandatory for production release.

**Support escalation rule**: Escalate to vendor support **only when preview contradicts public rules** and cannot be resolved via order options or manufacturing files.

## 1. First-Article Order Blockers

| Area | Item | Status | Next Action |
| --- | --- | --- | --- |
| Route A Assembly (OPEN vs Route B) | `docs/production/TOP_EDGE_PANEL_PLAN.md` §2 five-item gate (`JLC BOM/CPL (Route A only)`) | **BLOCKED (1/5 PASS)**: Item #5 PASS (`2026-12-12`, 14/14 C-numbers & 21/21 Top refs matched, temp stockouts do not trigger swaps); Items #1, #2, #3, #4 OPEN | Upload newly generated CI panel ZIP (with `TOOL1–TOOL4`, `FID1–FID3`, `y=38.5 mm` mousebites) to JLCPCB to verify Items #1, #2, #4; submit order when ready and upload CPL preview to verify Item #3. Unpaid test order `Y12` was cancelled (`2026-12-12`); Y13 was cancelled without payment on 2026-12-22. A replacement order is in preparation. |
| Route B Assembly (OPEN vs Route A) | Bare PCB + manual assembly (`docs/production/HAND_ASSEMBLY_MANUAL.md`) | **OPEN (vs Route A)** — Route B order `Y14` was approved by JLC with `JLC04161H-3313`, free `+/-20%`, and the EDA coupon; it is in customer confirmation / `待付款` status and the order list shows `￥0.00`, `包邮`, `未支付`. This stackup/tolerance pair also has the owner's prior successful-use precedent and is the established order standard; no vendor clarification is required. A pure-free order has no free production-proof confirmation: the observed checkout offered 2 confirmations for CNY 3 and multiple confirmations for CNY 10, so `不需要` was selected. The post-review customer `确认` releases manufacture on submitted files; it is not proof review. The free JLC customer code, manual order confirmation, free JD economy shipping, and combined-shipping preference were applied. JLC rejected `过孔盖油` for this four-layer configuration; the accepted checkout option `过孔塞油` denotes via plugging with solder-mask ink (`过孔塞孔（塞油墨）`). For Gerber files, production follows via attributes in the files. No payment was made. `J2` (`C601195`, 69-pad) fine pitch remains the main hand-soldering risk. Route A customer panel is outside the coupon's published single-board scope. | Leave `Y14` unpaid unless the owner authorizes production release with no pre-production proof review. Verify submitted Gerber/native manufacturing data and outstanding project blockers before production release. Keep local stencil/reflow/inspection lock. |
| First-Article Package Release | Manufacturing data review and production-release decision | **PREVIEW_ONLY_NOT_RELEASED** | Lock `JLC04161H-3313`, 1 oz outer / 0.5 oz inner, free `+/-20%` impedance tier, `ENIG 1 µin`, no thickness bevel, L1–L4 mapping; resolve 92 NPTH annular-ring items (`23 × 4` layers), 7 `H6/H7` fixture-clearance items (`0.92–1.99 mm`), and other project blockers. A pure-free order has no pre-production proof review; do not report customer confirmation as CAM verification. |

## 2. Pre-Order Layout Micro-Tweaks (Resolved `2026-12-14`, Archived in `archive/kicad-10-baseline`)

Historical KiCad `10.0.6` baseline (`archive/kicad-10-baseline`) passed `ERC 0/0`, `DRC 0 err / 4 baseline H6/H7 warn`, `Parity 0/0`, `BOM 0/0`, and was migrated to EasyEDA Pro `.eprj3` (`PCIe_to_M2_readonly_baseline/PCIe_to_M2.eprj3`) with all 5 items preserved:

1. **Top-edge MLCC flex-crack clearance (`C1–C4`) — RESOLVED**: Top board outline expanded `+0.25 mm` (`99.300 × 38.250 mm`, synced in `SPEC-PCIE-to-M.2.dxf`, `In1/In2` GND fill pulled back `0.50 mm` from top edge, Route A finished height remains `38.50 mm`); `C1–C4` rotated parallel to top edge (`Y=3.20 mm`, pad top `>= 2.725 mm` from board edge / `>= 2.975 mm` from Route A saw line) with relocated `Y=4.60 mm` GND vias.
2. **`/REFCLK_P` & `/REFCLK_N` via spacing + return-path vias — RESOLVED**: T3 vias staggered to `(62.65, 30.35)` and `(63.20, 31.15)` (`0.971 mm` center-to-center / `0.671 mm` hole-to-hole `>= 0.500 mm`), maintaining `In1.Cu` reference-plane continuity, paired GND return vias added across all 3 layer transitions, and intra-pair copper skew re-matched (`<= 0.000010 mm`).
3. **Layout polish (`2026-12-14`, updated `2026-12-21` on `feat/route-45deg-bus`)**: Non-HS acute copper slivers cleaned (`COUT1`/`COUT2` GND, `/EN`), 41 `TEARDROP` primitives added on non-HS `F.Cu`/`B.Cu` vias, 11 `J1` GND return stitching vias (`0.30 / 0.60 mm`) added at the gold-finger root (`j1gnd_tie_1` at `A12` was later removed during `lceda-pro` save; `A12` connects to `B.Cu` `GND` pour `ie1068` via `0.500 mm` thermal relief spokes, original stroke footprint fully covered in the `0c32288` historical snapshot Gerber per `docs/ENGINEERING_AUDIT.md`, RF behavior unmeasured), low-speed arc corner fillets added, `5.0 mm` grid GND stitching via array added, 9 HS pairs + peripheral control lines regularized to 45° parallel bus routing, `In1.Cu` `+12V` trace (`ie468`/`ie482`/`ie473`/`ie477`/`ie471`/`ie475`) rerouted `>= 0.500 mm` clear of the `J1` x4/x8 key notch with all copper regions rebuilt, `td_0025` shortened `0.140 mm` for `0.160 mm` `DACT1` mask clearance, and PCB component `Designator` silkscreen text hidden (`valueVisible=false`, per owner approval) while preserving pin-1/polarity silkscreen marks (`DACT1`, `U1`, `ie215`) and `TopAssemblyLayer.GTA`/BOM/CPL traceability.

## 3. Post-First-Article Production Release Gates (Do Not Block First-Article Order)

| Area | Gate | Verification Requirement |
| --- | --- | --- |
| J2 M.2 Socket (`C601195`) | Physical fit & solderability | Verify soldering, insertion orientation, and 2280 standoff alignment (`H3`). |
| J2 3.3 V Power Pin Sharing | Contact resistance `r_c` & thermal margin | Measure J2 contact resistance, per-pin current across 9× 3.3 V pins, and contact temp rise. Uncertainty band `18.32–27.87 mΩ`; if `r_c < 18.32 mΩ`, derate `<= 2.5 A` or respin. |
| RT8296A Buck (`3.3 V / 3 A`) | Electrical & thermal bring-up (`docs/design/DESIGN.md`) | Measure startup, no-load through `3 A` load regulation, output ripple, load-step transient, U1/L1 temp rise, loop stability, and current-limit margin with `L1 = 6.8 µH` (worst-case modeled peak `3.754 A` vs `3.8 A` `I_CL,min`). |
| Edge Thickness Screening | Safe slot insertion | Measure active gold-finger thickness per board; only boards within `1.44–1.70 mm` may enter a PCIe slot. |
| Target MT7916 Card | Functional & power validation | Confirm PCIe Gen3 x4 link stability, sustained Wi-Fi power draw, LED (`DACT1`), and no dependency on unrouted USB/BT sidebands. |
| NVMe M-key 2280 SSD & Bracket | Mechanical, electrical & link validation (MT7916 does not cover NVMe) | Verify SSD single/double-sided mechanical clearance (specifically `C1`/`C2` `0805` at `X=34.6–39.0 mm, Y=-3.20 mm` vs underside SSD components), 4.2 mm connector fit, external 2280 bracket (`NOT_AVAILABLE` in repo) mounting/grounding (`H3–H5`), chassis clearance, `+12 V/+3.3 V/REFCLK/PERST#` startup/brownout sequencing, `CLKREQ#` (`J2.52=GND`) host clock/wake behavior, Socket 3 host+SSD TX AC coupling, PCIe Gen3 x4 enumeration, and sustained NVMe load/thermal margin. |
| Production Release | Sign-off | Mark package `RELEASED` only after all gates above pass and are recorded. |

## 4. Rev 2 Backlog (Deferred — Not In This First-Article Run)

1. **Inductor margin**: Evaluate upgrading `L1` to `10 µH` (with adequate `Isat` / `Irms` rating) to increase peak-current margin below `3.8 A` `I_CL,min`.
2. **Debug test points**: Add dedicated test points for `+12V`, `+3V3`, `GND`, and `PERST#`.
3. **`PERST#` power-good gating**: Decide whether to add a `PG`-qualified reset hold circuit based on first-article startup/brownout measurements.
