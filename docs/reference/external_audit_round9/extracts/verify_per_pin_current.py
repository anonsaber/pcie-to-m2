#!/usr/bin/env python3
"""R9-② step 3b: INDEPENDENT verification of the per-pin current split.

The model in model_j2_per_pin_current.py is a full nodal solve. This script
rebuilds the same network as a resistive ladder and marches it backwards
(tail-recursion on the looking-in resistance, then a forward voltage walk),
which is a completely different code path. The two must agree.

Node index: n0 = spine foot (x=31.50, y=1.50); n1..n9 = the 9 pin taps in
order from the feed. Segments r_k connect n_{k-1} to n_k; tap R_k hangs from
n_k to the SSD-side node (ground reference).

Read-only.
"""

RHO = 1.68e-8
T_FCU = 35e-6
TAP_LEN = 2.3751


def r(length_mm, width_mm, t=T_FCU):
    return RHO * length_mm * 1e-3 / (width_mm * 1e-3 * t)


TRUNK = r(1.5456, 1.0) + r(3.8, 1.0) + r(1.5, 1.0) + r(4.0, 0.8) + r(14.45, 0.8)

# (pad, y, segment length from previous node in mm, tap width mm)
TAPS = [
    ("74", 5.0, 3.5, 0.3),
    ("72", 5.5, 0.5, 0.3),
    ("70", 6.0, 0.5, 0.3),
    ("18", 19.0, 13.0, 0.4),
    ("16", 19.5, 0.5, 0.3),
    ("14", 20.0, 0.5, 0.3),
    ("12", 20.5, 0.5, 0.4),
    ("4", 22.5, 2.0, 0.3),
    ("2", 23.0, 0.5, 0.3),
]
SEG_R = [r(t[2], 0.8) for t in TAPS]          # r_1 .. r_9
TAP_R = [r(TAP_LEN, t[3]) for t in TAPS]      # R_1 .. R_9


def ladder(i_total, r_contact_ohm):
    """Return ({pad: current_A}, R_in_ohm, {pad: tap-node voltage})."""
    Rk = [x + r_contact_ohm for x in TAP_R]

    tail = [0.0] * len(Rk)
    tail[-1] = Rk[-1]
    for k in range(len(Rk) - 2, -1, -1):
        Rdown = SEG_R[k + 1] + tail[k + 1]
        tail[k] = (Rk[k] * Rdown) / (Rk[k] + Rdown)

    R_in = TRUNK + SEG_R[0] + tail[0]
    v_src = i_total * R_in

    out, vnodes = {}, {}
    i_rem = i_total
    v = v_src - i_total * TRUNK          # voltage at the spine foot (n0)
    for k, (pad, y, _, _) in enumerate(TAPS):
        v -= i_rem * SEG_R[k]
        vnodes[pad] = v
        out[pad] = v / Rk[k]
        i_rem -= out[pad]
    return out, R_in, vnodes


def import_nodal():
    path = ("/home/okabe/Repo/pcie-to-m2/docs/reference/external_audit_round9/"
            "extracts/model_j2_per_pin_current.py")
    src = open(path).read()
    src = src[:src.index('print("=" * 78)')]
    ns = {}
    exec(compile(src, path, "exec"), ns)
    return ns


print("=" * 78)
print("Ladder (independent) vs nodal solve")
print("=" * 78)
ns = import_nodal()

for rc, itot in ((0.0, 3.0), (10.0, 3.0), (20.0, 3.0), (50.0, 3.0), (0.0, 2.27)):
    c_lad, R_in, vnodes = ladder(itot, rc * 1e-3)
    c_nod = ns["currents"](rc, itot, 0.0)
    worst = max(abs(c_lad[p] - c_nod[p]) / max(c_nod[p], 1e-12) for p, _, _, _ in TAPS)
    print(f"  r_contact={rc:5.1f} mOhm  I_total={itot:4.2f} A : "
          f"max rel diff = {worst:.2e}   R_in = {R_in*1e3:7.4f} mOhm   "
          f"sum ladder = {sum(c_lad.values()):.6f} A")

print()
print("=" * 78)
print("Baseline case: r_contact = 0, I_total = 3 A  (copper-only bound)")
print("=" * 78)
c_lad, R_in, vnodes = ladder(3.0, 0.0)
print(f"  source-side R_in = {R_in*1e3:.4f} mOhm ; V at L1.2 = {3.0*R_in*1e6:.2f} uV")
print(f"{'pad':>4} {'y':>6} {'V node uV':>12} {'I pin A':>10}")
for pad, y, _, w in TAPS:
    print(f"  {pad:>3} {y:>6.1f} {vnodes[pad]*1e6:>12.3f} {c_lad[pad]:>10.6f}")

print()
print("=" * 78)
print("Branch resistances (for reference)")
print("=" * 78)
for pad, y, seg, w in TAPS:
    print(f"  pin {pad:>3}: segment {seg:>5.2f} mm @ 0.8 mm = {r(seg,0.8)*1e3:7.4f} mOhm ; "
          f"tap {w:.1f} mm x {TAP_LEN} mm = {r(TAP_LEN,w)*1e3:7.4f} mOhm")
