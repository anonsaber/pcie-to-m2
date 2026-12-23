"""Compare the two-sided staircase experiment with a supplied cb59dd5 PCB, in mm."""

import argparse
import math
import re
from zipfile import ZipFile
from itertools import combinations
from pathlib import Path

from audit_high_speed_lengths import PAIRS, net_metrics
from audit_reference_continuity import point_segment_distance
from eprj3_parser import MIL_TO_MM, get_main_doc

NETS = {f"{pair}_{side}" for pair in PAIRS for side in "PN"}
BOARD = Path("PCIe_to_M2_readonly_baseline/pcb/PCIe_to_M2.epcb2")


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
    return segment_minima(segments)


def segment_minima(segments):
    gaps = {True: math.inf, False: math.inf}
    for (n, a, b), (m, c, d) in combinations(segments, 2):
        if n != m:
            paired = n[:-2] == m[:-2]
            gaps[paired] = min(gaps[paired], segment_gap(a, b, c, d) - 0.1575)
    if not all(math.isfinite(v) for v in gaps.values()):
        raise ValueError("Missing bus segments")
    return gaps


# L4 spacing adjustments are limited to these original segments.
SPREAD = set("""
ie1018 ie1034 ie651 ie652 ie656 ie675 ie685 ie701 ie710 ie715 ie720 ie742
ie745 ie750 ie770 ie771 ie773 ie774 ie777 ie778 ie793 ie794 ie795 ie796
ie797 ie798 ie800 ie802 ie803 ie804 ie805 ie807 ie808 ie810 ie811 ie813
ie814 ie815 ie817 ie818 ie819 ie821 r45_39 r45_41 r45_49 r45_51 r45_53
r45_57 r45_61 r45_63 r45_67 r45_68 r45_69 r45_73 r45_74 r45_77 r45_78
skw_PER3_1 skw_PER3_2 skw_PER3_3 skw_PER3_4 skw_PET3_1 skw_PET3_2
skw_PET3_3 skw_PET3_4
""".split())
SPLITS = {"ie1018": 4, "ie1034": 2, "skw_PET3_4": 2}


def check_spread(base, candidate):
    # Check each added PET3 step against its parent line, then compare
    # the two outer endpoints of the full chain to the original endpoints.
    for name in SPREAD:
        old = base.records["LINE", name][1]
        chain = [candidate.records["LINE", name][1]]
        for index in range(1, SPLITS.get(name, 0) + 1):
            chain.append(candidate.records["LINE", f"spread_{name}_{index}"][1])
        coords = {"startX", "startY", "endX", "endY"}
        for line in chain:
            if {k: v for k, v in line.items() if k not in coords} != {
                    k: v for k, v in old.items() if k not in coords}:
                raise ValueError(f"Changed L4 properties on {name}")
        for axis in "XY":
            for left, right in zip(chain, chain[1:]):
                if abs(left["end" + axis] - right["start" + axis]) * MIL_TO_MM > 1e-6:
                    raise ValueError(f"Broken L4 step on {name}")
            for line, key in ((chain[0], "start" + axis), (chain[-1], "end" + axis)):
                if abs(line[key] - old[key]) * MIL_TO_MM > 0.290001:
                    raise ValueError(f"Unexpected L4 displacement on {name}")


def fixed(doc):
    allowed = SPREAD | {f"spread_{name}_{i}" for name, count in SPLITS.items()
                        for i in range(1, count + 1)}
    return {key: body for key, (_, body) in doc.records.items()
            if key[0] != "POURED" and not (body.get("netName") in NETS and (
                (key[0] == "LINE" and body.get("layerId") == 1)
                or (body.get("layerId") == 2 and (key[0] == "ARC" or key[1].startswith("fold_")
                                               or (key[0] == "LINE" and key[1] in allowed)))
            ))}


def check_gerber(doc, path):
    """Match actual Route A circular strokes to source nets at 10 nm resolution."""
    from gerbonara import GerberFile
    from gerbonara.graphic_objects import Line

    with ZipFile(path) as archive:
        drill = archive.read("Drill_PTH_Through_Via.DRL").decode()
        hits = {(float(x), float(y)) for x, y in re.findall(r"X([.0-9-]+)Y([.0-9-]+)", drill)}
        returns = {tuple(round(v["center" + axis] * MIL_TO_MM, 5) for axis in "XY")
                   for name, v in doc.iter_type("VIA") if name.startswith("j1gnd_v")}
        if len(returns) != 11 or not returns <= hits:
            raise ValueError("Missing J1 return drill hits")
        for layer, name in enumerate(("Gerber_TopLayer.GTL", "Gerber_BottomLayer.GBL"), 1):
            artwork = GerberFile.from_string(archive.read(name).decode())
            lines = [(o.x1, o.y1, o.x2, o.y2) for o in artwork.objects
                     if isinstance(o, Line) and math.isclose(o.aperture.diameter, 0.1575)]
            matched = []
            for ident, line in doc.iter_type("LINE"):
                if line["layerId"] != layer or line["netName"] not in NETS:
                    continue
                src = [line[k] * MIL_TO_MM for k in ("startX", "startY", "endX", "endY")]
                stroke = next((v for v in lines if all(abs(a - b) <= 0.00000501
                                                       for a, b in zip(v, src))), None)
                if stroke is None:
                    raise ValueError(f"Unmatched source line {ident} in {name}")
                lines.remove(stroke)
                matched.append((line["netName"], stroke[:2], stroke[2:]))
            if lines:
                raise ValueError(f"Unexpected 0.1575 mm strokes in {name}")
            gaps = segment_minima(matched)
            print(f"{name}: {len(matched)} lines, inter {gaps[False]:.8f}, intra {gaps[True]:.8f}")
            if gaps[False] < 0.25 or round(gaps[True], 5) < 0.1524:
                raise ValueError(f"Spacing regression in {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("candidate", nargs="?", type=Path, default=BOARD)
    parser.add_argument("--gerber", type=Path, help="Native Route A ZIP (gerbonara 1.6.3)")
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
        if new[False] < max(0.25, old[False]) or round(new[True], 5) < 0.1524:
            raise ValueError("Bus spacing regression")
    check_spread(base, candidate)
    if args.gerber:
        check_gerber(candidate, args.gerber)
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
