"""Compare the L1 staircase experiment with a supplied cb59dd5 PCB, in mm."""

import argparse
import math
from itertools import combinations
from pathlib import Path

from audit_high_speed_lengths import PAIRS, net_metrics
from audit_reference_continuity import point_segment_distance
from eprj3_parser import MIL_TO_MM, get_main_doc

NETS = {f"{pair}_{side}" for pair in PAIRS for side in "PN"}
BOARD = Path("PCIe_to_M2/pcb/PCIe_to_M2.epcb2")


def segment_gap(a, b, c, d):
    def cross(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    if cross(a, b, c) * cross(a, b, d) < 0 and cross(c, d, a) * cross(c, d, b) < 0:
        return 0.0
    return min(point_segment_distance(p, q, r) for p, q, r in
               ((a, c, d), (b, c, d), (c, a, b), (d, a, b)))


def track_gaps(doc, layer):
    segments = []
    for _, line in doc.iter_type("LINE"):
        net = line["netName"]
        if line["layerId"] != layer or net not in NETS:
            continue
        if not math.isclose(line["width"] * MIL_TO_MM, 0.1575, abs_tol=1e-7):
            raise ValueError(f"Changed width on {net}")
        segments.append((net, *(tuple(line[k + axis] * MIL_TO_MM for axis in "XY")
                                for k in ("start", "end"))))
    gaps = {True: math.inf, False: math.inf}
    for (n, a, b), (m, c, d) in combinations(segments, 2):
        if n != m:
            paired = n[:-2] == m[:-2]
            gaps[paired] = min(gaps[paired], segment_gap(a, b, c, d) - 0.1575)
    if not all(math.isfinite(v) for v in gaps.values()):
        raise ValueError("Missing bus segments")
    return gaps


def fixed(doc):
    # Only L1 HS lines, the ten L4 returns and regenerated fills can change.
    return {key: body for key, (_, body) in doc.records.items()
            if key[0] != "POURED" and not (body.get("netName") in NETS and (
                (key[0] == "LINE" and body.get("layerId") == 1)
                or (body.get("layerId") == 2 and (key[0] == "ARC" or key[1].startswith("fold_")))
            ))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("candidate", nargs="?", type=Path, default=BOARD)
    args = parser.parse_args()
    base, candidate = [get_main_doc(p.resolve(), "PCB") for p in (args.base, args.candidate)]
    if fixed(base) != fixed(candidate):
        raise ValueError("PCB primitives changed outside the permitted routing and fills")
    if any(b.get("netName") in NETS for _, b in candidate.iter_type("ARC")):
        raise ValueError("Unexpected high-speed arc")
    if len(candidate.iter_type("TEARDROP")) != 41:
        raise ValueError("Unexpected taper count")
    # The old line-only minimum is an upper bound on the old minimum
    # including arcs. Enforce this stricter bound on ALL new segments.
    for layer in (1, 2):
        old, new = (track_gaps(d, layer) for d in (base, candidate))
        print(f"Layer ID {layer}: inter-pair (lines) {old[False]:.8f} -> {new[False]:.8f}, "
              f"intra-pair {old[True]:.8f} -> {new[True]:.8f}")
        if new[False] < old[False] or round(new[True], 5) < 0.1524:
            raise ValueError("Bus spacing regression")
    for pair in PAIRS:
        old, new = [[net_metrics(doc, pair + suffix)[0] for suffix in ("_P", "_N")]
                    for doc in (base, candidate)]
        growth = sum(new) / sum(old) - 1
        skew = abs(new[0] - new[1])
        print(f"{pair:6} P+N {sum(old):.6f} -> {sum(new):.6f}, {growth:+.4%}, skew {skew:.9f}")
        if min(new) <= 0 or growth > 0.05 or skew > 0.001:
            raise ValueError(f"{pair} outside budget")


if __name__ == "__main__":
    main()
