# Design Specification (`PCIe_to_M2`)

## 1. Architecture & Scope
- **Function**: Passive-signal PCIe Gen3 x4 (x8 mechanical / x4 electrical gold-finger edge `J1`) to M.2 M-Key 2280 (`J2`, 67 contacts: `1–58, 67–75`, key notch `59–66` absent).
- **Power**: Host `12 V` PCIe rail → synchronous buck `U1` (`RT8296AHZSP`, `C259730`, `3 A` IC rating) → `3.3 V` M.2 rail (continuous product target **`<= 2.5 A` / `<= 8.25 W`**; `3 A` retained as engineering stress test only). Host `3.3 V` / `3.3Vaux` pins (`A9`/`A10`/`B8`/`B10`) are **isolated / no-connect**: no `3.3Vaux` net exists in the schematic or PCB, and the `PEDET` sideband pull-up (`RPEDET1`) runs from the buck `+3V3` rail, not from the host rail.
- **Explicit Exclusions**: No USB, Bluetooth sideband, SMBus management, redriver/retimer, PCIe Gen4, or Gen5.

## 2. Mechanical Envelope & Holes
- **Board outline**: `99.300 × 38.250 × 1.600 mm` (`BOARD_OUTLINE` layer `11` synced with `SPEC-PCIE-to-M.2.dxf`: 27 lines, 5 arcs, 5 mechanical holes; top edge expanded `+0.25 mm`, historical KiCad `Y=-0.25 mm`).
- **Finished-height hard limit (Route A panel only)**: `38.5 mm` (`38.25 mm` design + `0.25 mm` saw offset into empty top process strip).
- **Coordinate convention**: Top-view `y=0` is the J1 gold-finger edge (`KiCad Y=38`, `Gerber Y=0`); top-view `y=38.25` is the M.2/J2 far edge (`KiCad Y=-0.25`, `Gerber Y=-38.25`).
- **M.2 2260 / 2280 mounting datum**: `2280 mounting center` at `(105.10,14)` via external adapter anchored to `H4`/`H5` (`x=92.00`), `20.00 mm` beyond the on-board 2260 standoff `H3` at `(85.10,14)`.
- **PCB mechanical holes (`H3–H5`) + `J2` built-in locating holes**:
  - `H3`: M.2 2260 grounded standoff at `(85.10,14)` (`Custom:M2_2260_standoff_GND_H3`, Ø3.20 mm PTH)
  - `H4`, `H5`: 2× Ø3.4 mm M3 NPTH tail mounting holes at `(92.00,20)` / `(92.00,8)` for 2280 bracket (`Custom:M3_NPTH_3.4mm`)
  - `J2` built-in locating holes: Ø1.10 mm / Ø1.60 mm NPTH slots integrated in the native `J2` footprint (replaces historical standalone KiCad `H6`/`H7`)
- **J1 Edge Connector**: x8 mechanical width, x4 active electrical span (`64` active contacts), `1.60 mm` inner-layer copper keepout along card edge, x8-only dummy region 4-layer copper-free and unplated.

## 3. Stackup & High-Speed Differential Pairs
- **Stackup**: JLCPCB `JLC04161H-3313` 4-layer FR-4 (`F.Cu` 1 oz / `In1.Cu` GND 0.5 oz / `In2.Cu` GND 0.5 oz / `B.Cu` 1 oz).
- **Impedance**: Nominal `85 Ω` differential (`0.1575 mm` width / `0.1524 mm` gap), JLCPCB free `+/-20%` order tier.
- **Canonical High-Speed Pin Map (`J1` PCIe Edge ↔ `J2` M.2 M-Key, audited by `tools/audit_external_pinmap.py`)**:

| Signal | J1 Pins | Net Pair | J2 Pins |
| --- | --- | --- | --- |
| PCIe Lane 0 Host TX | B14 / B15 | `PET0_P` / `PET0_N` | 49 / 47 |
| PCIe Lane 0 Host RX | A16 / A17 | `PER0_P` / `PER0_N` | 43 / 41 |
| PCIe Lane 1 Host TX | B19 / B20 | `PET1_P` / `PET1_N` | 37 / 35 |
| PCIe Lane 1 Host RX | A21 / A22 | `PER1_P` / `PER1_N` | 31 / 29 |
| PCIe Lane 2 Host TX | B23 / B24 | `PET2_P` / `PET2_N` | 25 / 23 |
| PCIe Lane 2 Host RX | A25 / A26 | `PER2_P` / `PER2_N` | 19 / 17 |
| PCIe Lane 3 Host TX | B27 / B28 | `PET3_P` / `PET3_N` | 13 / 11 |
| PCIe Lane 3 Host RX | A29 / A30 | `PER3_P` / `PER3_N` | 7 / 5 |
| Reference Clock | A13 / A14 | `REFCLK_P` / `REFCLK_N` | 55 / 53 |

- **Locked Intra-Pair P/N Skew** (verified against `tools/audit_high_speed_lengths.py` by `tools/audit_document_drift.py`, exact 6-decimal tolerance `±0.000005 mm`):

**P/N Skew**: REFCLK `0.000062 mm`, PET0 `0.000007 mm`, PET1 `0.000014 mm`, PET2 `0.000013 mm`, PET3 `0.000000 mm`, PER0 `0.000002 mm`, PER1 `0.000011 mm`, PER2 `0.000020 mm`, PER3 `0.000003 mm`, Max `0.000062 mm` at six decimals (see [staircase comparison](../STAIRCASE_REVIEW.md)).

- **45° Parallel-Bus Routing Discipline** (enforced by `tools/audit_routing_style_45deg.py`): All 9 high-speed differential pairs (`REFCLK`, `PET0–3`, `PER0–3`) and peripheral control lines (`PERST#`, `PEWAKE#`, `PRSNT#`) are routed strictly with `0° / 45° / 90°` segments (`0` arbitrary-angle diagonal segments), with 45°-chamfered skew-matching meanders and `0` `TEARDROP` primitives on the native EasyEDA Pro board (audited via `--allow-no-teardrops`; historical KiCad baseline had 41 teardrops).

## 4. Power Budget & Buck Stage (`RT8296AHZSP`)
- **Input**: `12 V` PCIe slot (`CIN1`, `CIN2`: 2× `10 µF 50V X7R 1206`).
- **Output & Product Target**: `3.3 V` rail using `RT8296AHZSP` (`3 A` IC rating, `3.8 A` minimum peak current limit).
  - **Product continuous target (Rev A release gate)**: **`<= 2.5 A` / `<= 8.25 W`** (aligned with the PCI-SIG M.2 Socket 3 `2.5 A` budget; worst-case buck `ILpeak = 3.254 A` at `12.96 V / 5.44 µH / 300 kHz` retains `546 mA` / `14.4%` margin below `3.8 A` `Ilim_min`).
  - **Target load boundary**: 5 GHz-only M.2 Wi-Fi NICs (e.g. MT7916; **Rev A adapter validation pending on first-article hardware**) and low-power PCIe Gen3 client NVMe SSDs within the `<= 2.5 A` (`<= 8.25 W`) continuous envelope. Reference manufacturer baseline: **SK hynix Gold P31** (PCIe Gen3 x4 M.2 2280, official Product Brief: `6.3 W` active under 128 KB QD32 sequential write ≈ `1.91 A` @ `3.3 V` / `2.01 A` @ `3.135 V`, `< 50 mW` idle, `3.3 V ± 5%`). Note that client product briefs quoting BAPCo MobileMark average active power (e.g. **Intel SSD 670p** `80 mW`, **Intel SSD 760p** `50 mW`) do **not** represent sustained sequential-write or PS0 burst current. High-power/workstation NVMe drives and `3 A` continuous operation are **not promised** for Rev A; instantaneous transient peak capability and `3 A` margin are characterized on first-article hardware.
  - **Feedback & passives**: `RFB1 = 75 kΩ 1%`, `RFB2 = 24 kΩ 1%` → `Vout ≈ 3.30 V` (`3.2017–3.4008 V` worst-case static bounds leave `66.74 mV` lower / `64.24 mV` upper static headroom inside the `3.135–3.465 V` NVMe window, independent of load — retain `1%` BOM for Rev A and upgrade to `0.1%`, recovering **`43.84 mV`** lower / **`46.18 mV`** upper margin, only if first-article `2.5 A` bidirectional-transient or steady-state measurements fail); `RCOMP1 = 13 kΩ`, `CCOMP1 = 3.3 nF`; `L1 = 6.8 µH` (`CKST0605-6.8uH/M`, `Isat = 7.0 A`, `~2.0×` over nominal `3 A` `ILpeak = 3.52 A` and `+9.4%` over `6.4 A` max current limit); `COUT1/COUT2/C1/C2`: 4× `22 µF 16V X5R 0805`.
- **J2 Power Pin Sharing**: 9× `3.3 V` pins fed via `In1.Cu` `1.524–1.600 mm` trunk (`1.600 mm` at `Y=1.50–2.70 mm`, `1.524 mm` at `Y=2.70–5.30 mm` with `X=25.10→24.98 mm` jog, `1.575 mm` at `Y=5.60–22.95 mm`) + `F.Cu` tie + `4` stitching vias (2 per feed end: upper `(25.10, 1.50)`/`(25.90, 1.90)`, lower `(25.10, 22.95)`/`(26.00, 23.00)`). Historical KiCad model predicted peak per-pin current `~0.456 A` at `3 A` (`~0.380 A` linearly scaled at `2.5 A`, `24%` below `0.5 A/pin`; `r_c = 30 mΩ` assumed, uncertainty band `18.32–27.87 mΩ`); verify terminal voltage drop and thermal rise on first article (`docs/OPEN_GAPS.md`).

## 5. First-Article Bring-Up Verification

Electrical criteria are specified in `docs/production/JLC_ORDER_CHECKLIST.md` §3; remaining release gates are tracked in `docs/OPEN_GAPS.md` §3.

Before marking the design `RELEASED` for the `<= 2.5 A` (`<= 8.25 W`) product target:
1. Screen active gold-finger card-edge thickness (`1.44–1.70 mm` only) and inspect edge burrs before slot insertion.
2. Verify `3.3 V` rail startup overshoot (`<= 3.465 V`), no-load / `0.5 A` / `1 A` / `2 A` / **`2.5 A` release-gate** regulation (`3.135–3.465 V` at J2, final veto), output ripple (`< 50 mV pk-pk`), bidirectional load-step transients (`light → 2.5 A` droop `>= 3.135 V`, `2.5 A → light` overshoot `<= 3.465 V`, recording slew rate/duration/BW), `U1`/`L1` thermal rise, and loop stability; optionally run **`3 A` engineering stress test** to characterize additional margin (not a Rev A release blocker).
3. Verify J2 `3.3 V` terminal voltage drop and contact/housing temperature rise at `2.5 A` sustained (re-characterize `r_c` / per-pin sharing only if promoting above `2.5 A`).
4. Verify **MT7916 M.2 2280 Wi-Fi card** fit, cold-boot / reboot, link stability at **the card's own supported PCIe gen/width**, sustained Wi-Fi load, and `DACT1` activity LED; separately verify **target low-power PCIe Gen3 x4 NVMe SSD** fit, full **PCIe Gen3 x4** link enumeration, and sustained load/thermal behavior.
