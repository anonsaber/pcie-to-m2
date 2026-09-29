#!/usr/bin/env python3
"""R9-② step 3: per-pin current distribution model for the J2 /+3V3 feed.

Geometry is taken from measure_3v3_topology.py output (F.Cu, outer layer
1 oz = 35 um copper).

Model
-----
Lumped lumped-network:

  L1.2 -> 1.0 mm trunk -> y=1.50 bus -> x=31.50 spine (21.5 mm @ 0.8 mm)
       -> 9 pin taps -> pad land -> contact resistance -> SSD-side 3V3 node

The SSD side is modelled as ONE node (worst case for imbalance: a low
impedance internal SSD rail). Copper: R = rho*L/(w*t), rho = 1.68e-8 ohm.m.
The nodal system is solved exactly by Gaussian elimination (no numpy).

Read-only. No repository files are modified.
"""

RHO = 1.68e-8        # ohm.m at 20 C
T_FCU = 35e-6        # m  (outer layer 1 oz)

SEG = []             # (label, node_a, node_b, resistance_ohm)
S = "L1.2"           # source node


def _r(length_mm, width_mm, t=T_FCU):
    """Resistance of a straight copper trace in ohms."""
    return RHO * length_mm * 1e-3 / (width_mm * 1e-3 * t)


# ---------------------------------------------------------------- trunk/bus
SEG.append(("S->A  1.0mm @1.5456", S, "x13.05_y6.8", _r(1.5456, 1.0)))
SEG.append(("A->B  1.0mm @3.8000", "x13.05_y6.8", "x13.05_y3.0", _r(3.8, 1.0)))
SEG.append(("B->C  1.0mm @1.5000", "x13.05_y3.0", "x13.05_y1.5", _r(1.5, 1.0)))
SEG.append(("C->D  0.8mm @4.0000", "x13.05_y1.5", "x17.05_y1.5", _r(4.0, 0.8)))
SEG.append(("D->E  0.8mm @14.450", "x17.05_y1.5", "x31.50_y1.5", _r(14.45, 0.8)))

# -------------------------------------------------- spine x=31.50, w=0.8 mm
SPINE_Y = [1.5, 5.0, 5.5, 6.0, 19.0, 19.5, 20.0, 20.5, 22.5, 23.0]
SPINE_BOTTOM = "x31.50_y1.5"          # same physical node as the bus corner
for i, y in enumerate(SPINE_Y):
    if i == 0:
        continue
    lo, hi = SPINE_Y[i - 1], y
    a = SPINE_BOTTOM if lo == 1.5 else f"S{lo:.1f}"
    SEG.append((f"spine {lo:.1f}->{hi:.1f} 0.8mm @{hi-lo:.1f}",
                a, f"S{hi:.1f}",
                RHO * (hi - lo) * 1e-3 / (0.8e-3 * T_FCU)))

# ------------------------------------------------------------- pin taps
# (pad, spine y, tap width)  -- measured from measure_j2_power_pins.py
PINS = [
    ("74", 5.0, 0.3), ("72", 5.5, 0.3), ("70", 6.0, 0.3),
    ("18", 19.0, 0.4), ("16", 19.5, 0.3), ("14", 20.0, 0.3),
    ("12", 20.5, 0.4), ("4", 22.5, 0.3), ("2", 23.0, 0.3),
]
TAP_LEN = 31.5 - 29.1249          # 2.3751 mm, pad centre -> spine
for pad, y, w in PINS:
    SEG.append((f"pin{pad} tap {w}mm@{TAP_LEN:.4f}",
                f"S{y:.1f}", f"P{pad}",
                RHO * TAP_LEN * 1e-3 / (w * 1e-3 * T_FCU)))

NODES = {n for seg in SEG for n in seg[1:3]}
TRUNK_OHM = RHO * 1.5456e-3 / (1.0e-3 * T_FCU) + RHO * 3.8e-3 / (1.0e-3 * T_FCU) \
    + RHO * 1.5e-3 / (1.0e-3 * T_FCU) + RHO * 4.0e-3 / (0.8e-3 * T_FCU) \
    + RHO * 14.45e-3 / (0.8e-3 * T_FCU)


def _solve(A, b):
    """Gaussian elimination with partial pivoting."""
    n = len(A)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        M[col], M[piv] = M[piv], M[col]
        d = M[col][col]
        M[col] = [x / d for x in M[col]]
        for r in range(n):
            if r != col and M[r][col] != 0.0:
                f = M[r][col]
                M[r] = [a - f * c for a, c in zip(M[r], M[col])]
    return [row[n] for row in M]


def currents(r_contact_mohm, i_total=3.0, r_ssd_mohm=0.0):
    """Return {pin: current_A} for the 9 J2 power pins.

    r_contact_mohm == 0 short-circuits the pin land straight to the SSD node
    (the pin node is then a fixed 0 V node, not an unknown).
    """
    zero_contact = r_contact_mohm == 0.0
    fixed = {"SSD"} | ({f"P{p}" for p, _, _ in PINS} if zero_contact else set())
    nodes = sorted(NODES | {"SSD"})
    idx = {nd: i for i, nd in enumerate(nodes)}
    free = [nd for nd in nodes if nd not in fixed]
    fi = {nd: i for i, nd in enumerate(free)}
    nf = len(free)
    A = [[0.0] * nf for _ in range(nf)]
    b = [0.0] * nf

    def add(i, j, g):
        if i in fi:
            A[fi[i]][fi[i]] += g
            if j in fi:
                A[fi[i]][fi[j]] -= g
        if j in fi:
            A[fi[j]][fi[j]] += g
            if i in fi:
                A[fi[j]][fi[i]] -= g

    for _, na, nb, r in SEG:
        add(na, nb, 1.0 / r)

    b[fi[S]] = i_total

    if not zero_contact:
        for pad, _, _ in PINS:
            add(f"P{pad}", "SSD", 1.0 / (r_contact_mohm * 1e-3))

    if r_ssd_mohm > 0 and not zero_contact:
        for (p1, _, _), (p2, _, _) in zip(PINS, PINS[1:]):
            i, j = f"P{p1}", f"P{p2}"
            add(i, j, 1.0 / (r_ssd_mohm * 1e-3))

    v = _solve(A, b)
    vp = {nd: val for nd, val in zip(free, v)}
    for nd in fixed:
        vp[nd] = 0.0

    if zero_contact:
        res = {}
        for pad, y, w in PINS:
            res[pad] = (vp[f"S{y:.1f}"] - 0.0) / _r(TAP_LEN, w)
        return res
    return {pad: vp[f"P{pad}"] / (r_contact_mohm * 1e-3) for pad, _, _ in PINS}


print("=" * 78)
print("J2 /+3V3 feed network -- geometry-derived lumped model (F.Cu, 35 um)")
print("=" * 78)
print(f"{'segment':<34} {'R mOhm':>9}")
for name, _, _, r in SEG:
    print(f"  {name:<32} {r*1e3:>9.4f}")
print(f"\n  trunk L1.2 -> spine start : {TRUNK_OHM*1e3:9.4f} mOhm")

print()
print("=" * 78)
print("Per-pin source-side copper resistance (contact excluded)")
print("=" * 78)
order = [5.0, 5.5, 6.0, 19.0, 19.5, 20.0, 20.5, 22.5, 23.0]
run = {}
s = 0.0
for i, y in enumerate(order):
    s += RHO * (y - (order[i - 1] if i else 1.5)) * 1e-3 / (0.8e-3 * T_FCU)
    run[y] = s
print(f"{'pin':>4} {'tap':>8} {'spine':>9} {'trunk+spine+tap':>19}")
for pad, y, w in sorted(PINS, key=lambda t: -t[1]):
    tap = RHO * TAP_LEN * 1e-3 / (w * 1e-3 * T_FCU)
    print(f"  {pad:>3} {tap*1e3:>8.4f} {run[y]*1e3:>9.4f} "
          f"{(TRUNK_OHM+run[y]+tap)*1e3:>19.4f}")

print()
print("=" * 78)
print("Current split at I_total = 3.000 A  (pins ordered feed-near -> feed-far)")
print("=" * 78)
hdr = " ".join(f"{p:>7}" for p, _, _ in PINS)
print(f"{'r_contact':>9} {hdr} {'max':>8} {'>0.5A':>6}")
for rc in (0.0, 2.0, 5.0, 10.0, 12.0, 15.0, 20.0, 30.0, 50.0):
    c = currents(rc, 3.0, 0.0)
    vals = [c[p] for p, _, _ in PINS]
    print(f"{rc:>8.1f}m " + " ".join(f"{v:>7.4f}" for v in vals)
          + f" {max(vals):>8.4f} {sum(1 for v in vals if v > 0.5):>6}")

print()
print("=" * 78)
print("Sensitivity A: SSD internal rail impedance between adjacent pins")
print("               (contact resistance held at 20 mOhm -- with an ideal")
print("                contact the pins are equipotential and r_ssd is moot)")
print("=" * 78)
print(f"{'r_ssd mOhm':>10} {'max pin A':>10} {'worst pin':>10} {'min pin A':>10}")
for rssd in (0.0, 5.0, 10.0, 20.0, 50.0, 100.0):
    c = currents(20.0, 3.0, rssd)
    print(f"{rssd:>10.1f} {max(c.values()):>10.4f} "
          f"{max(c, key=c.get):>10} {min(c.values()):>10.4f}")

print()
print("=" * 78)
print("Sensitivity B: total load current (copper-only bound, r_contact = 0)")
print("=" * 78)
for itot in (1.5, 2.0, 2.27, 2.5, 3.0, 3.5, 4.0):
    c = currents(0.0, itot, 0.0)
    print(f"  I_total = {itot:5.2f} A  ->  max pin = {max(c.values()):.4f} A"
          f"  (pin {max(c, key=c.get)})")

print()
print("=" * 78)
print("Contact-resistance crossover for max pin = 0.500 A @ 3.0 A total")
print("=" * 78)
lo, hi = 0.0, 200.0
for _ in range(200):
    mid = (lo + hi) / 2
    if max(currents(mid, 3.0, 0.0).values()) > 0.5:
        lo = mid
    else:
        hi = mid
print(f"  r_contact = {lo:.3f} mOhm  (below this the copper-only bound "
      f"exceeds 0.5 A on pin 74)")

print()
print("=" * 78)
print("Thermal cross-check on the 0.8 mm spine")
print("=" * 78)
for itot in (2.27, 3.0):
    c = currents(0.0, itot, 0.0)
    r_spine = sum(r for n, _, _, r in SEG if n.startswith("spine"))
    print(f"  I_total = {itot} A: spine start {itot:.3f} A -> far end "
          f"{c['2']+c['4']+c['12']:.3f} A;  spine R = {r_spine*1e3:.3f} mOhm;  "
          f"max I^2R = {(itot**2*r_spine)*1000:.1f} mW")
    # 0.3 mm tap at 0.6 A
    r_tap = RHO * TAP_LEN * 1e-3 / (0.3e-3 * T_FCU)
    i74 = c["74"]
    print(f"    pin74 = {i74:.4f} A on {r_tap*1e3:.3f} mOhm tap -> "
          f"{(i74**2*r_tap)*1000:.3f} mW;  current density in tap = "
          f"{i74/(0.3e-3*35e-6)*1e-6:.3f} MA/cm^2")
