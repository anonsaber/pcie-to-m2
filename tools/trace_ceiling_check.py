#!/usr/bin/env python3
"""Independent reproduction of the J2 9-pin feed analysis, plus the missing piece.

Why this exists
---------------
The docs quote 0.4561 A / 18.32 mOhm (landed) and 0.4974 A (the "copper-only
bound"). Two problems worth resolving before quoting them to anyone:

 1. 0.4974 A was derived with the second feed attached at node B (bottom of the
    spine). The *landed* board attaches it at the real branch point M, which
    sits 3.840 mOhm before B. Different attachment -> different optimum.
 2. 0.4974 A and 0.5581 A @ r_c=10 mOhm were being compared side by side in
    my own notes as if they were one regime; they are not (optimal vs actual
    feed resistance).

This script rebuilds the node set with M as a real branch point, checks it
against the committed figures, then answers the question that was never asked:
what is the copper-only bound for the *landed* attachment point?
"""
from __future__ import annotations

import importlib.util
import contextlib
import io
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXTRACT = os.path.join(
    REPO, "docs/reference/external_audit_round9/extracts",
    "compare_remediation_variants.py",
)
LIMIT = 0.5

spec = importlib.util.spec_from_file_location("crm", EXTRACT)
crm = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()):
    spec.loader.exec_module(crm)

N = crm.N
SEG = crm.SEG_R          # [B->S0, S0->S1, ..., S7->S8]
TR = crm.TRUNK           # SRC->B at 0.8 mm, 14.356 mOhm

# ---- landed geometry, split at the real branch point M ---------------------
# SRC -> M : rail 6.8456 mm @1.0 mm (6.476 mOhm) + short 12.05 mm @0.8 mm
#                (5.040 mOhm) = 10.516 mOhm
# M -> B  : 6.40 mm @ 0.8 mm = 3.840 mOhm
# M -> S8 : 21.45 mm @1.6 mm (12.870) + 6.40 mm @0.6 mm (5.120) = 17.990 mOhm
R_SRC_M = 10.516e-3
R_M_B = 3.840e-3
R_M_S8_LANDED = 17.990e-3


def currents(feed_res, rc, attach="M"):
    """Pin currents for total current 3 A into SRC.

    attach="M" -> the landed board: the 2nd feed leaves the trunk at M, so the
                  far end S8 sees SRC->M + feed, NOT SRC->B + feed.
    attach="B" -> the reference script's convention: feed in series after B.
    """
    names = ["SRC", "M", "B"] + [f"S{k}" for k in range(N)] + ["SSD"]
    idx = {nd: i for i, nd in enumerate(names)}
    n = len(names)
    A = [[0.0] * n for _ in range(n)]
    b = [0.0] * n
    b[idx["SRC"]] = 3.0

    def add(a, c, g):
        A[idx[a]][idx[a]] += g
        A[idx[c]][idx[c]] += g
        A[idx[a]][idx[c]] -= g
        A[idx[c]][idx[a]] -= g

    add("SRC", "M", 1.0 / R_SRC_M)
    add("M", "B", 1.0 / R_M_B)
    if attach == "B":
        # feed in series after B: the path to S8 goes THROUGH B
        add("B", f"S{N-1}", 1.0 / feed_res)
    else:
        add("M", f"S{N-1}", 1.0 / feed_res)
    add("B", "S0", 1.0 / SEG[0])
    for k in range(N - 1):
        add(f"S{k}", f"S{k+1}", 1.0 / SEG[k + 1])
    for k in range(N):
        add(f"S{k}", "SSD", 1.0 / crm.K(k, rc))

    free = [nd for nd in names if nd != "SSD"]
    fi = {nd: i for i, nd in enumerate(free)}
    m = len(free)
    M_ = [[A[fi[a]][fi[c]] for c in free] + [b[fi[a]]] for a in free]
    for c in range(m):
        p = max(range(c, m), key=lambda rr: abs(M_[rr][c]))
        M_[c], M_[p] = M_[p], M_[c]
        d = M_[c][c]
        M_[c] = [x / d for x in M_[c]]
        for rr in range(m):
            if rr != c and M_[rr][c] != 0.0:
                f = M_[rr][c]
                M_[rr] = [x - f * y for x, y in zip(M_[rr], M_[c])]
    v = [0.0] * m
    for c in range(m - 1, -1, -1):
        v[c] = M_[c][m] - sum(M_[c][d2] * v[d2] for d2 in range(c + 1, m))
    sol = {nd: 0.0 for nd in names}
    sol["SSD"] = 0.0
    for nd, i in fi.items():
        sol[nd] = v[i]
    i_ss = [(sol[f"S{k}"] - sol["SSD"]) / crm.K(k, rc) for k in range(N)]
    return i_ss


def peak(feed_res, rc, attach="M"):
    i_ss = currents(feed_res, rc, attach)
    return max(i_ss), max(range(N), key=lambda k: abs(i_ss[k]))


def crossover(feed_res, attach="M", lo=0.0, hi=5000.0):
    """r_c at which the peak pin hits the 0.5 A limit."""
    if peak(feed_res, hi * 1e-3, attach)[0] > LIMIT:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        if peak(feed_res, mid * 1e-3, attach)[0] > LIMIT:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def best_feed(rc, attach="M", hi_m=2000.0):
    """Sweep feed resistance for the best achievable peak."""
    best = None
    for i in range(4001):
        fm = 0.05 + hi_m * i / 4000.0
        p, _ = peak(fm * 1e-3, rc * 1e-3, attach)
        if best is None or p < best[0]:
            best = (p, fm)
    return best


print("=" * 76)
print("0) SANITY: reproduce the committed figures")
print("=" * 76)
p30, k30 = peak(R_M_S8_LANDED, 30e-3)
print(f"  landed feed 17.990 mOhm @ r_c=30 mOhm : {p30:.4f} A "
      f"({100*p30/LIMIT:.1f} %), worst pin {k30}")
print(f"    committed docs say                  : 0.4561 A (91.2 %), pin 74")
print(f"  crossover r_c                          : "
      f"{crossover(R_M_S8_LANDED):.2f} mOhm   (committed: 18.32)")

print()
print("=" * 76)
print("1) The 0.4974 A figure, and which attachment point it belongs to")
print("=" * 76)
for attach in ("B", "M"):
    b = best_feed(0.0, attach)
    print(f"  attach={attach}: r_c=0 optimum feed={b[1]:.3f} mOhm "
          f"-> {b[0]:.4f} A ({100*b[0]/LIMIT:.1f} %)")
    print(f"             landed feed {R_M_S8_LANDED*1e3:.3f} mOhm "
          f"-> {peak(R_M_S8_LANDED, 0.0, attach)[0]:.4f} A "
          f"({100*peak(R_M_S8_LANDED, 0.0, attach)[0]/LIMIT:.1f} %)")

print()
print("=" * 76)
print("2) r_c sweep, landed feed, both attachment points")
print("=" * 76)
print(f"{'r_c (mOhm)':>10} | {'attach M (landed)':>18} | {'attach B (plan)':>16}")
for rc in (0.0, 10.0, 18.32, 20.0, 25.0, 30.0, 50.0, 100.0, 120.0):
    pm = peak(R_M_S8_LANDED, rc * 1e-3, "M")
    pb = peak(R_M_S8_LANDED, rc * 1e-3, "B")
    print(f"{rc:>10.2f} | {pm[0]:>9.4f} A {100*pm[0]/LIMIT:>6.1f} % "
          f"| {pb[0]:>7.4f} A {100*pb[0]/LIMIT:>6.1f} %")

print()
print("=" * 76)
print("3) What the real (landed-attachment) copper-only bound is")
print("=" * 76)
for rc in (0.0, 5.0, 10.0, 18.32, 30.0):
    b = best_feed(rc, "M")
    a = peak(R_M_S8_LANDED, rc * 1e-3, "M")
    print(f"  r_c={rc:>5.2f} mOhm | landed {a[0]:.4f} A ({100*a[0]/LIMIT:5.1f} %) "
          f"| best possible {b[0]:.4f} A ({100*b[0]/LIMIT:5.1f} %) "
          f"at feed={b[1]:.2f} mOhm")

print()
print("=" * 76)
print("5) FINE sweep of the r_c=0 copper-only bound (the 0.3599 A question)")
print("=" * 76)
print("   The docs claim a 0.3599 A / 72.0 % floor '与挂点无关'. Verify it.")
print()


def best_feed_fine(rc, attach, lo_m, hi_m, steps=40001):
    best = None
    for i in range(steps):
        fm = lo_m + (hi_m - lo_m) * i / (steps - 1)
        p, _ = peak(fm * 1e-3, rc * 1e-3, attach)
        if best is None or p < best[0]:
            best = (p, fm)
    return best


for attach in ("M", "B"):
    b = best_feed_fine(0.0, attach, 0.05, 12.0, 12000)
    print(f"  r_c = 0 mOhm, attach {attach}: optimum feed = {b[1]:.4f} mOhm "
          f"-> {b[0]:.4f} A ({100*b[0]/LIMIT:.2f} %)")

print()
for attach in ("M", "B"):
    b = best_feed_fine(30.0, attach, 0.05, 20.0, 12000)
    print(f"  r_c = 30 mOhm, attach {attach}: optimum feed = {b[1]:.4f} mOhm "
          f"-> {b[0]:.4f} A ({100*b[0]/LIMIT:.2f} %)")

print()
print("   Docs also claim: widening the trunk to 4.0 mm -> R ~ 9 mOhm -> "
      "0.368 A (73.6 %).")
print("   Check that claim at its own operating point:")
for rc in (0.0, 30.0):
    for fm in (4.05, 5.55, 9.03, 9.62, 15.416, 17.99):
        p = peak(fm * 1e-3, rc * 1e-3, "M")[0]
        print(f"     r_c={rc:>4.0f} mOhm, feed={fm:>6.3f} mOhm -> "
              f"{p:.4f} A ({100*p/LIMIT:5.2f} %)")
    print()
print("=" * 76)


def peak_3feed(r_mid, rc):
    names = ["SRC", "M", "B"] + [f"S{k}" for k in range(N)] + ["SSD"]
    idx = {nd: i for i, nd in enumerate(names)}
    n = len(names)
    A = [[0.0] * n for _ in range(n)]
    b = [0.0] * n
    b[idx["SRC"]] = 3.0

    def add(a, c, g):
        A[idx[a]][idx[a]] += g
        A[idx[c]][idx[c]] += g
        A[idx[a]][idx[c]] -= g
        A[idx[c]][idx[a]] -= g

    add("SRC", "M", 1.0 / R_SRC_M)
    add("M", "B", 1.0 / R_M_B)
    add("M", f"S{N-1}", 1.0 / R_M_S8_LANDED)
    add("M", "S4", 1.0 / r_mid)
    add("B", "S0", 1.0 / SEG[0])
    for k in range(N - 1):
        add(f"S{k}", f"S{k+1}", 1.0 / SEG[k + 1])
    for k in range(N):
        add(f"S{k}", "SSD", 1.0 / crm.K(k, rc * 1e-3))

    free = [nd for nd in names if nd != "SSD"]
    fi = {nd: i for i, nd in enumerate(free)}
    m = len(free)
    M_ = [[A[fi[a]][fi[c]] for c in free] + [b[fi[a]]] for a in free]
    for c in range(m):
        p = max(range(c, m), key=lambda rr: abs(M_[rr][c]))
        M_[c], M_[p] = M_[p], M_[c]
        d = M_[c][c]
        M_[c] = [x / d for x in M_[c]]
        for rr in range(m):
            if rr != c and M_[rr][c] != 0.0:
                f = M_[rr][c]
                M_[rr] = [x - f * y for x, y in zip(M_[rr], M_[c])]
    v = [0.0] * m
    for c in range(m - 1, -1, -1):
        v[c] = M_[c][m] - sum(M_[c][d2] * v[d2] for d2 in range(c + 1, m))
    sol = {nd: 0.0 for nd in names}
    sol["SSD"] = 0.0
    for nd, i in fi.items():
        sol[nd] = v[i]
    i_ss = [(sol[f"S{k}"] - 0.0) / crm.K(k, rc * 1e-3) for k in range(N)]
    return max(i_ss)


print()
print("=" * 76)
print("7) Trunk-width sweep (does the doc's 4.0 mm -> 0.368 A hold?)")
print("   Widening the trunk lowers BOTH the feed and the M->B branch, which")
print("   changes the M-node split. Feasible max is 1.60 mm (DRC).")
print("=" * 76)

RHO = 1.68e-8          # ohm*m, copper, same as the committed models
T_INNER = 17.5e-6      # internal layer copper, 0.5 oz
T_OUTER = 35.0e-6      # outer layer copper, 1 oz


def peak_wide_raw(r_src_m, r_m_b, r_m_s8, rc):
    names = ["SRC", "M", "B"] + [f"S{k}" for k in range(N)] + ["SSD"]
    idx = {nd: i for i, nd in enumerate(names)}
    n = len(names)
    A = [[0.0] * n for _ in range(n)]
    b = [0.0] * n
    b[idx["SRC"]] = 3.0

    def add(a, c, g):
        A[idx[a]][idx[a]] += g
        A[idx[c]][idx[c]] += g
        A[idx[a]][idx[c]] -= g
        A[idx[c]][idx[a]] -= g

    add("SRC", "M", 1.0 / r_src_m)
    add("M", "B", 1.0 / r_m_b)
    add("M", f"S{N-1}", 1.0 / r_m_s8)
    add("B", "S0", 1.0 / SEG[0])
    for k in range(N - 1):
        add(f"S{k}", f"S{k+1}", 1.0 / SEG[k + 1])
    for k in range(N):
        add(f"S{k}", "SSD", 1.0 / crm.K(k, rc * 1e-3))

    free = [nd for nd in names if nd != "SSD"]
    fi = {nd: i for i, nd in enumerate(free)}
    m = len(free)
    M_ = [[A[fi[a]][fi[c]] for c in free] + [b[fi[a]]] for a in free]
    for c in range(m):
        p = max(range(c, m), key=lambda rr: abs(M_[rr][c]))
        M_[c], M_[p] = M_[p], M_[c]
        d = M_[c][c]
        M_[c] = [x / d for x in M_[c]]
        for rr in range(m):
            if rr != c and M_[rr][c] != 0.0:
                f = M_[rr][c]
                M_[rr] = [x - f * y for x, y in zip(M_[rr], M_[c])]
    v = [0.0] * m
    for c in range(m - 1, -1, -1):
        v[c] = M_[c][m] - sum(M_[c][d2] * v[d2] for d2 in range(c + 1, m))
    sol = {nd: 0.0 for nd in names}
    sol["SSD"] = 0.0
    for nd, i in fi.items():
        sol[nd] = v[i]
    i_ss = [(sol[f"S{k}"] - 0.0) / crm.K(k, rc * 1e-3) for k in range(N)]
    return max(i_ss)


def peak_trunk_wide(w_mm, rc, stub_mm=0.6):
    """Widen the In1.Cu trunk to w_mm; the F.Cu stub stays at its built width.

    Built geometry check: trunk 21.45 mm @1.6 mm @17.5 um = 12.870 mOhm,
    stub 6.40 mm @0.6 mm @35 um = 5.120 mOhm, total 17.990 mOhm,
    M->B 6.40 mm @0.8 mm @35 um = 3.840 mOhm.
    """
    r_m_b = 6.40e-3 * RHO / (w_mm * 1e-3 * T_OUTER)
    r_m_s8 = (21.45e-3 * RHO / (w_mm * 1e-3 * T_INNER)
              + 6.40e-3 * RHO / (stub_mm * 1e-3 * T_OUTER))
    return peak_wide_raw(R_SRC_M, r_m_b, r_m_s8, rc)


print(f"{'trunk w':>9} | {'r_m_b':>7} | {'r_m_s8':>7} | {'r_c=30 peak':>13} | "
      f"{'r_c=0 peak':>12}")
for w in (0.8, 1.2, 1.6, 2.0, 2.4, 3.0, 4.0):
    rms = 6.40e-3 * RHO / (w * 1e-3 * T_OUTER)
    rmbs = (21.45e-3 * RHO / (w * 1e-3 * T_INNER)
            + 6.40e-3 * RHO / (0.6 * 1e-3 * T_OUTER))
    p30 = peak_trunk_wide(w, 30.0)
    p0 = peak_trunk_wide(w, 0.0)
    print(f"{w:>7.1f}mm | {rms*1e3:>6.3f} | {rmbs*1e3:>6.3f} | "
          f"{p30:>9.4f} A {100*p30/LIMIT:5.1f}% | {p0:>8.4f} A {100*p0/LIMIT:5.1f}%")
print()
print("  Landed as built = 1.6 mm trunk + 0.6 mm stub -> 17.990 mOhm feed,")
print("  0.4561 A (91.2 %). Compare against the doc's claim of 4.0 mm ->")
print("  '~9 mOhm' -> 0.368 A (73.6 %).")

print()
print("  The doc's sentence says 'widen the In1.Cu trunk to 4.0 mm', so the")
print("  M->B leg stays at its built 0.8 mm (3.840 mOhm). Re-run that exact")
print("  scenario, stub held at the built 0.6 mm:")
R_M_B_BUILT = 3.840e-3
STUB_0P6 = 6.40e-3 * RHO / (0.6e-3 * T_OUTER)          # 5.120 mOhm
print(f"  stub 6.40 mm @0.6 mm @35 um = {STUB_0P6*1e3:.3f} mOhm")
for w in (1.6, 2.4, 3.0, 4.0):
    trunk = 21.45e-3 * RHO / (w * 1e-3 * T_INNER)
    feed = trunk + STUB_0P6
    p = peak_wide_raw(R_SRC_M, R_M_B_BUILT, feed, 30.0)
    print(f"    trunk {w:>4.1f} mm -> {trunk*1e3:>6.3f} mOhm + stub -> "
          f"feed {feed*1e3:>6.3f} mOhm -> {p:.4f} A ({100*p/LIMIT:5.1f} %)")
print()
print("  Doc claim for the 4.0 mm case: '~9 mOhm' -> 0.368 A (73.6 %).")
print("  Correct value above is the reproducible one.")

print()
print("=" * 76)
print("8) Would a 3rd feed point (mid-spine S4) beat the 2-feed ceiling?")
print("   This is the one thing moving J2 / nearby parts could actually buy.")
print("=" * 76)
for rc in (0.0, 10.0, 30.0):
    row = []
    for fm in (0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0):
        p = peak_3feed(fm * 1e-3, rc)
        row.append(f"{fm}mOhm->{p:.4f}")
    cur = peak(R_M_S8_LANDED, rc * 1e-3, "M")
    print(f"  r_c={rc:>4.0f} mOhm | 2-feed landed {cur[0]:.4f} A "
          f"({100*cur[0]/LIMIT:5.1f} %)")
    print(f"      3-feed mid: " + "  ".join(row))
