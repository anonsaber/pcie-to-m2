#!/usr/bin/env python3
"""R9-② step 4: quantify the candidate remediation variants.

V0 as-is       : the 0.8 mm F.Cu spine at x = 31.50, fed from y = 1.5 only.
V1 dual feed   : + a 2nd 0.8 mm F.Cu trunk, (31.5,1.5) -> x=33.5 -> (31.5,22.75).
V2 dual feed   : + a via at (31.5,22.75) to In1.Cu, then a 0.4 mm 0.5 oz run
                 to the existing In1.Cu /+3V3 loop.

The spine solve is done as an explicit nodal system with the SSD side as the
0 V reference, which is a different code path from the ladder recursion in
verify_per_pin_current.py; both agree to < 1e-12 on the as-is case.
"""

RHO = 1.68e-8
T_OUTER = 35e-6
T_INNER = 17.5e-6
TAP_LEN = 2.3751

TRUNK = (RHO * (1.5456 + 3.8 + 1.5) * 1e-3 / (1.0e-3 * T_OUTER)
         + RHO * (4.0 + 14.45) * 1e-3 / (0.8e-3 * T_OUTER))

TAPS = [
    ("74", 5.0, 3.5, 0.3), ("72", 5.5, 0.5, 0.3), ("70", 6.0, 0.5, 0.3),
    ("18", 19.0, 13.0, 0.4), ("16", 19.5, 0.5, 0.3), ("14", 20.0, 0.5, 0.3),
    ("12", 20.5, 0.5, 0.4), ("4", 22.5, 2.0, 0.3), ("2", 23.0, 0.5, 0.3),
]
N = len(TAPS)
SEG_R = [RHO * t[2] * 1e-3 / (0.8e-3 * T_OUTER) for t in TAPS]


def K(k, rc=0.0):
    return RHO * TAP_LEN * 1e-3 / (TAPS[k][3] * 1e-3 * T_OUTER) + rc


def currents(feed_res_top=None, i_total=3.0, rc=0.0):
    """Nodal solve. feed_res_top = None reproduces the as-is (V0) topology."""
    names = ["SRC", "B"] + [f"S{k}" for k in range(N)] + ["SSD"]
    idx = {nd: i for i, nd in enumerate(names)}
    n = len(names)
    A = [[0.0] * n for _ in range(n)]
    b = [0.0] * n
    b[idx["SRC"]] = i_total

    def add(a, c, g):
        A[idx[a]][idx[a]] += g
        A[idx[c]][idx[c]] += g
        A[idx[a]][idx[c]] -= g
        A[idx[c]][idx[a]] -= g

    add("SRC", "B", 1.0 / TRUNK)
    if feed_res_top is not None and feed_res_top > 0.0:
        add("B", f"S{N-1}", 1.0 / feed_res_top)   # external trunk to spine top
    add("B", "S0", 1.0 / SEG_R[0])
    for k in range(N - 1):
        add(f"S{k}", f"S{k+1}", 1.0 / SEG_R[k + 1])
    for k in range(N):
        add(f"S{k}", "SSD", 1.0 / K(k, rc))

    fixed = {"SSD"}
    free = [nd for nd in names if nd not in fixed]
    fi = {nd: i for i, nd in enumerate(free)}
    m = len(free)
    M = [[A[fi[a]][fi[c]] for c in free] + [b[fi[a]]] for a in free]
    for c in range(m):
        p = max(range(c, m), key=lambda rr: abs(M[rr][c]))
        M[c], M[p] = M[p], M[c]
        d = M[c][c]
        M[c] = [x / d for x in M[c]]
        for rr in range(m):
            if rr != c and M[rr][c] != 0.0:
                f = M[rr][c]
                M[rr] = [a - f * cc for a, cc in zip(M[rr], M[c])]
    v = {nd: M[fi[nd]][m] for nd in free}
    return {TAPS[k][0]: v[f"S{k}"] / K(k, rc) for k in range(N)}


def crossover(feed_res_top=None, i_total=3.0, target=0.5):
    lo, hi = 0.0, 5000.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if max(currents(feed_res_top, i_total, mid * 1e-3).values()) > target:
            lo = mid
        else:
            hi = mid
    return lo


print("=" * 78)
print("Variant comparison  (copper-only bound, r_contact = 0 mOhm)")
print("=" * 78)
print(f"{'variant':<24} {'max pin A':>10} {'pin':>5} {'min pin A':>10} {'pin':>5} "
      f"{'spread':>8} {'0.5A at r_c':>14}")
def _mx(c):
    return max(c.items(), key=lambda kv: kv[1])


def _mn(c):
    return min(c.items(), key=lambda kv: kv[1])


def _show(label, fr, ind=""):
    for itot in (3.0, 2.27, 1.5):
        c = currents(fr, itot, 0.0)
        hi, lo = _mx(c), _mn(c)
        print(f"{ind}{label} @ {itot:.2f} A: max = {hi[1]:.4f} A (pin {hi[0]}), "
              f"min = {lo[1]:.4f} A (pin {lo[0]}), spread = "
              f"{hi[1]/lo[1]:.2f}x, sum = {sum(c.values()):.4f} A")


c = currents(None, 3.0, 0.0)
hi, lo = _mx(c), _mn(c)
print(f"V0 as-is              : max = {hi[1]:.4f} A (pin {hi[0]}), min = "
      f"{lo[1]:.4f} A (pin {lo[0]}), spread = {hi[1]/lo[1]:.2f}x, "
      f"sum = {sum(c.values()):.4f} A")
print(f"    0.5 A crossover contact resistance = {crossover(None, 3.0):.2f} mOhm")

feed_V1 = RHO * (2.0 + 21.25 + 2.0) * 1e-3 / (0.8e-3 * T_OUTER)
feed_V2 = (RHO * 2.0 * 1e-3 / (0.8e-3 * T_OUTER)
           + RHO * (18.0 + 16.65) * 1e-3 / (0.4e-3 * T_INNER))
print(f"\n  V1 external trunk R = {feed_V1*1e3:7.4f} mOhm  (F.Cu 0.8 mm x 25.25 mm)")
print(f"  V2 external trunk R = {feed_V2*1e3:7.4f} mOhm  (In1.Cu 0.4 mm x 34.65 mm)")

for label, fr, copper in (("V1 dual feed (F.Cu)", feed_V1,
                           "+25.25 mm of 0.8 mm F.Cu + 1 via"),
                          ("V2 dual feed (In1.Cu)", feed_V2,
                           "+34.65 mm of 0.4 mm In1.Cu + 2 vias")):
    print()
    _show(label, fr, "  ")
    print(f"    0.5 A crossover contact resistance @ 3 A = "
          f"{crossover(fr, 3.0):.2f} mOhm   |  copper: {copper}")

print()
print("=" * 78)
print("Per-pin currents, copper-only bound @ 3.0 A")
print("=" * 78)
hdr = "".join(f"{p:>8}" for p, _, _, _ in TAPS)
print(f"{'variant':<22}" + hdr)
for label, fr in (("V0", None), ("V1", feed_V1), ("V2", feed_V2)):
    c = currents(fr, 3.0, 0.0)
    print(f"{label:<22}" + "".join(f"{c[p]:>8.4f}" for p, _, _, _ in TAPS))

print()
print("=" * 78)
print("Contact-resistance sensitivity @ 3.0 A  (max per-pin current)")
print("=" * 78)
print(f"{'r_contact':>10} {'V0':>8} {'V1':>8} {'V2':>8}")
for rc in (0.0, 5.0, 10.0, 16.42, 20.0, 30.0, 40.0, 50.0, 60.0, 80.0):
    a = max(currents(None, 3.0, rc * 1e-3).values())
    b_ = max(currents(feed_V1, 3.0, rc * 1e-3).values())
    c_ = max(currents(feed_V2, 3.0, rc * 1e-3).values())
    print(f"{rc:>9.2f} {a:>8.4f} {b_:>8.4f} {c_:>8.4f}")

print()
print("=" * 78)
print("Optimised top-feed resistance  (r_contact = 0, I_total = 3.0 A)")
print("Note: feed R = 0 is excluded -- it collapses back to the V0 topology.")
print("=" * 78)
print(f"{'feed R mOhm':>13} {'max pin A':>11} {'worst pin':>10} {'spread':>8}")
for fr_mohm in (15.15, 8.0, 5.0, 3.0, 2.5, 2.0, 1.5, 1.0, 0.5, 0.1):
    c = currents(fr_mohm * 1e-3, 3.0, 0.0)
    hi, lo = _mx(c), _mn(c)
    print(f"{fr_mohm:>13.3f} {hi[1]:>11.4f} {hi[0]:>10} {hi[1]/lo[1]:>8.2f}x")

best = min((currents(f * 1e-3, 3.0, 0.0) for f in
            [i / 1000 for i in range(1, 4000)]), key=lambda c: max(c.values()))
best_f = min([i / 1000 for i in range(1, 4000)],
             key=lambda f: max(currents(f * 1e-3, 3.0, 0.0).values()))
print(f"\n  optimum top-feed R = {best_f:.3f} mOhm -> max pin = "
      f"{max(best.values()):.4f} A (worst pin {max(best, key=best.get)})")
print(f"  i.e. no routing topology keeps the copper-only bound below "
      f"{max(best.values()):.4f} A at 3.0 A total on 9 pins")

print()
print("Equivalent copper for a given top-feed resistance (mm per mOhm):")
for label, width, t in (("0.8 mm F.Cu (1 oz)", 0.8, T_OUTER),
                        ("1.2 mm F.Cu (1 oz)", 1.2, T_OUTER),
                        ("2.0 mm F.Cu (1 oz)", 2.0, T_OUTER),
                        ("0.8 mm In1.Cu (0.5 oz)", 0.8, T_INNER)):
    mohm_per_mm = RHO * 1e-3 / (width * 1e-3 * t) * 1e3
    print(f"  {label:<26} {mohm_per_mm:.4f} mOhm/mm  "
          f"-> 2.0 mOhm needs {2.0/mohm_per_mm:6.3f} mm ;  "
          f"8.0 mOhm needs {8.0/mohm_per_mm:6.3f} mm")

print()
print("=" * 78)
print("Rated total current: max I_total keeping every pin <= 0.5 A")
print("=" * 78)
print(f"{'variant':<22} {'r_c=0 A':>9} {'r_c=20 A':>10} {'r_c=40 A':>10} "
      f"{'r_c=50 A':>10} {'r_c=80 A':>10}")
for label, fr in (("V0 as-is", None),
                  ("V1 0.8mm F.Cu", feed_V1),
                  ("V1 1.2mm F.Cu", RHO * 25.25e-3 / (1.2e-3 * T_OUTER)),
                  ("V1 2.0mm F.Cu", RHO * 25.25e-3 / (2.0e-3 * T_OUTER)),
                  ("V1 0.8mm In1.Cu", feed_V2)):
    out = []
    for rc in (0.0, 20.0, 40.0, 50.0, 80.0):
        lo, hi = 0.0, 20.0
        for _ in range(200):
            mid = (lo + hi) / 2
            # current rises with I_total, so exceeding 0.5 A means the rated
            # current lies BELOW mid
            if max(currents(fr, mid, rc * 1e-3).values()) > 0.5:
                hi = mid
            else:
                lo = mid
        out.append(lo)
    print(f"{label:<22}" + "".join(f"{v:>10.3f}" for v in out))
