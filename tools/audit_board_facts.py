#!/usr/bin/env python3
"""Full-surface physical board facts snapshot & drift gate.

Extracts an exhaustive, deterministic JSON snapshot (`docs/board_facts.json`)
directly from `PCIe_to_M2_native/pcb/PCB1.epcb2` so ANY physical change (outline,
pours, teardrops, vias, components, per-net/per-layer track widths & lengths,
or 9-pair PCIe differential lengths & same-layer coupling separation) surfaces
explicitly in git PR diffs even when no dedicated rule or prose doc mentions it.

Usage:
  python3 tools/audit_board_facts.py           # verify live PCB matches docs/board_facts.json
  python3 tools/audit_board_facts.py --update  # regenerate docs/board_facts.json from live PCB
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import difflib
import hashlib
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eprj3_parser import LAYER_BOTTOM, LAYER_IN1, LAYER_IN2, LAYER_TOP, MIL_TO_MM, get_main_doc

ROOT = Path(__file__).resolve().parent.parent
NATIVE_PCB = ROOT / "PCIe_to_M2_native" / "pcb" / "PCB1.epcb2"
SNAPSHOT_PATH = ROOT / "docs" / "board_facts.json"

COPPER_LAYERS = {
    LAYER_TOP: "L1_Top",
    LAYER_BOTTOM: "L2_Bottom",
    LAYER_IN1: "L15_In1",
    LAYER_IN2: "L16_In2",
}

DIFF_PAIRS = (
    ("REFCLK", "REFCLK_P", "REFCLK_N"),
    ("PET0", "PET0_P", "PET0_N"),
    ("PET1", "PET1_P", "PET1_N"),
    ("PET2", "PET2_P", "PET2_N"),
    ("PET3", "PET3_P", "PET3_N"),
    ("PER0", "PER0_P", "PER0_N"),
    ("PER1", "PER1_P", "PER1_N"),
    ("PER2", "PER2_P", "PER2_N"),
    ("PER3", "PER3_P", "PER3_N"),
)

SEPARATION_SCREEN_MM = 0.65
SEPARATION_STEP_MM = 0.25


def _point_seg_dist(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 == 0.0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def _compute_separation_mm(
    p_segs_by_layer: dict[int, list[tuple[float, float, float, float]]],
    n_segs_by_layer: dict[int, list[tuple[float, float, float, float]]],
    threshold_mm: float = SEPARATION_SCREEN_MM,
) -> float:
    """Cumulative length of P segments whose sampled midpoint is > threshold_mm from any same-layer N segment."""
    sep_len = 0.0
    for layer, p_segs in p_segs_by_layer.items():
        n_segs = n_segs_by_layer.get(layer)
        if not n_segs:
            continue
        for x1, y1, x2, y2 in p_segs:
            seg_len = math.hypot(x2 - x1, y2 - y1)
            if seg_len <= 1e-6:
                continue
            steps = max(1, int(math.ceil(seg_len / SEPARATION_STEP_MM)))
            dl = seg_len / steps
            for i in range(steps):
                frac = (i + 0.5) / steps
                mx = x1 + frac * (x2 - x1)
                my = y1 + frac * (y2 - y1)
                dmin = min(_point_seg_dist(mx, my, nx1, ny1, nx2, ny2) for nx1, ny1, nx2, ny2 in n_segs)
                if dmin > threshold_mm:
                    sep_len += dl
    return round(sep_len, 2)


def _extract_outline(pcb) -> dict:
    xs: list[float] = []
    ys: list[float] = []
    arc_count = 0
    poly_count = 0
    for _, b in pcb.iter_type("POLY"):
        if b.get("layerId") != 11:
            continue
        poly_count += 1
        path = b.get("path") or []
        i = 0
        while i < len(path):
            tok = path[i]
            if isinstance(tok, str):
                if tok.upper() == "ARC":
                    arc_count += 1
                    i += 2  # skip 'ARC' and bulge/angle parameter
                else:
                    i += 1
                continue
            if i + 1 < len(path) and isinstance(path[i + 1], (int, float)):
                xs.append(float(path[i]) * MIL_TO_MM)
                ys.append(-float(path[i + 1]) * MIL_TO_MM)
                i += 2
            else:
                i += 1
    if not xs:
        return {"poly_count": poly_count, "arc_count": arc_count}
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    return {
        "poly_count": poly_count,
        "arc_count": arc_count,
        "x_min_mm": round(x_min, 3),
        "x_max_mm": round(x_max, 3),
        "y_min_mm": round(y_min, 3),
        "y_max_mm": round(y_max, 3),
        "width_mm": round(x_max - x_min, 3),
        "height_mm": round(y_max - y_min, 3),
    }


def extract_board_facts(pcb_path: Path) -> dict:
    pcb = get_main_doc(pcb_path.resolve(), "PCB")

    # 1. Primitive totals
    primitive_counts = {
        typ: len(list(pcb.iter_type(typ)))
        for typ in ("COMPONENT", "LINE", "ARC", "VIA", "POUR", "POLY", "REGION", "TEARDROP")
    }

    # 2. Pours (outline definition + actual POURED fill geometry normalized hash)
    def _walk_geom_tokens(obj, xs: list[float], ys: list[float], flat_tokens: list) -> None:
        if isinstance(obj, list):
            i = 0
            while i < len(obj):
                tok = obj[i]
                if isinstance(tok, list):
                    _walk_geom_tokens(tok, xs, ys, flat_tokens)
                    i += 1
                elif isinstance(tok, str):
                    flat_tokens.append(tok)
                    if tok.upper() == "ARC" and i + 1 < len(obj):
                        val = obj[i + 1]
                        flat_tokens.append(round(float(val), 3) if isinstance(val, (int, float)) else val)
                        i += 2
                    else:
                        i += 1
                elif i + 1 < len(obj) and isinstance(tok, (int, float)) and isinstance(obj[i + 1], (int, float)):
                    x_mm = round(float(tok) * MIL_TO_MM, 3)
                    y_mm = round(-float(obj[i + 1]) * MIL_TO_MM, 3)
                    xs.append(x_mm)
                    ys.append(y_mm)
                    flat_tokens.extend((x_mm, y_mm))
                    i += 2
                else:
                    flat_tokens.append(tok)
                    i += 1

    poured_by_pour_id: dict[str, list] = {}
    for prid, pb in pcb.iter_type("POURED"):
        try:
            parsed_id = json.loads(prid)
            target_id = parsed_id[1] if isinstance(parsed_id, list) and len(parsed_id) >= 2 else prid
        except Exception:
            target_id = prid
        poured_by_pour_id[target_id] = pb.get("pourFill") or []

    pours = []
    for rid, b in pcb.iter_type("POUR"):
        raw_path = b.get("path") or b.get("outline") or []
        xs: list[float] = []
        ys: list[float] = []
        outline_tokens: list = []
        _walk_geom_tokens(raw_path, xs, ys, outline_tokens)
        outline_hash = hashlib.sha256(
            json.dumps(outline_tokens, separators=(",", ":")).encode("utf-8")
        ).hexdigest()[:16]

        # Canonicalize actual POURED fill regions (fill, strokeWidth, and normalized ring paths)
        fill_regions = poured_by_pour_id.get(rid, [])
        region_hashes: list[str] = []
        fill_ring_count = 0
        fill_vertex_count = 0
        fill_true_count = 0
        stroke_only_count = 0
        for region in fill_regions:
            is_dict = isinstance(region, dict)
            r_paths = region.get("path") if is_dict else region
            r_fill = bool(region.get("fill", False)) if is_dict else True
            r_stroke = round(float(region.get("strokeWidth", 0)), 3) if is_dict else 0.0
            if r_fill:
                fill_true_count += 1
            else:
                stroke_only_count += 1
            if not isinstance(r_paths, list):
                continue
            rings = r_paths if (r_paths and isinstance(r_paths[0], list)) else [r_paths]
            local_ring_hashes: list[str] = []
            for ring in rings:
                rxs: list[float] = []
                rys: list[float] = []
                rtoks: list = []
                _walk_geom_tokens(ring, rxs, rys, rtoks)
                if not rtoks:
                    continue
                fill_ring_count += 1
                fill_vertex_count += len(rxs)
                rh = hashlib.sha256(
                    json.dumps(rtoks, separators=(",", ":")).encode("utf-8")
                ).hexdigest()
                local_ring_hashes.append(rh)
            local_ring_hashes.sort()
            reg_sig = {
                "fill": r_fill,
                "strokeWidth": r_stroke,
                "rings": local_ring_hashes,
            }
            region_hashes.append(
                hashlib.sha256(
                    json.dumps(reg_sig, sort_keys=True, separators=(",", ":")).encode("utf-8")
                ).hexdigest()
            )
        region_hashes.sort()
        filled_hash = hashlib.sha256(
            json.dumps(region_hashes, separators=(",", ":")).encode("utf-8")
        ).hexdigest()[:16]

        pour_entry = {
            "layer": COPPER_LAYERS.get(b.get("layerId"), f"L{b.get('layerId')}"),
            "net": b.get("netName", ""),
            "vertex_count": len(xs),
            "outline_geometry_sha256": outline_hash,
            "filled_region_count": len(fill_regions),
            "filled_fill_true_count": fill_true_count,
            "filled_stroke_only_count": stroke_only_count,
            "filled_ring_count": fill_ring_count,
            "filled_vertex_count": fill_vertex_count,
            "filled_geometry_sha256": filled_hash,
        }
        if xs:
            pour_entry.update({
                "x_min_mm": min(xs),
                "x_max_mm": max(xs),
                "y_min_mm": min(ys),
                "y_max_mm": max(ys),
            })
        pours.append(pour_entry)
    pours.sort(key=lambda x: (x["layer"], x["net"], x["outline_geometry_sha256"]))

    # 3. Vias (summary + exact sorted coordinates)
    via_by_size = Counter()
    via_by_net = Counter()
    vias = []
    for _, b in pcb.iter_type("VIA"):
        hole_mm = round(float(b.get("holeDiameter", 0)) * MIL_TO_MM, 3)
        outer_mm = round(float(b.get("viaDiameter", 0)) * MIL_TO_MM, 3)
        x_mm = round(float(b.get("centerX", 0)) * MIL_TO_MM, 3)
        y_mm = round(-float(b.get("centerY", 0)) * MIL_TO_MM, 3)
        net = b.get("netName") or "<unassigned>"
        via_by_size[f"{hole_mm:.3f}/{outer_mm:.3f}mm"] += 1
        via_by_net[net] += 1
        vias.append({
            "net": net,
            "x_mm": x_mm,
            "y_mm": y_mm,
            "drill_mm": hole_mm,
            "outer_mm": outer_mm,
        })
    vias.sort(key=lambda v: (v["net"], v["x_mm"], v["y_mm"], v["drill_mm"], v["outer_mm"]))

    # 4. Components
    components = []
    for rid, b in pcb.iter_type("COMPONENT"):
        attrs = b.get("attrs") or {}
        dev_raw = attrs.get("DeviceName", "")
        try:
            dev_name = json.loads(dev_raw).get("name", dev_raw)
        except Exception:
            dev_name = str(dev_raw)
        components.append({
            "id_prefix": rid[:12],
            "device": dev_name,
            "layer": COPPER_LAYERS.get(b.get("layerId"), f"L{b.get('layerId')}"),
            "x_mm": round(float(b.get("x", 0)) * MIL_TO_MM, 3),
            "y_mm": round(-float(b.get("y", 0)) * MIL_TO_MM, 3),
            "angle_deg": round(float(b.get("angle", 0)), 2),
        })
    components.sort(key=lambda c: (c["device"], c["x_mm"], c["y_mm"], c["id_prefix"]))

    # 5. Per-net, per-layer copper track widths & lengths + diff-pair segment collector
    net_layer_stats: dict[str, dict[str, dict]] = defaultdict(dict)
    raw_net_layer_widths: dict[tuple[str, str], list[float]] = defaultdict(list)
    raw_net_layer_lens: dict[tuple[str, str], float] = defaultdict(float)

    diff_nets = {n for _, p, n_ in DIFF_PAIRS for n in (p, n_)}
    diff_segs: dict[str, dict[int, list[tuple[float, float, float, float]]]] = defaultdict(lambda: defaultdict(list))
    diff_len_mm: dict[str, float] = defaultdict(float)
    diff_layers: dict[str, set[int]] = defaultdict(set)

    for _, b in pcb.iter_type("LINE"):
        lid = b.get("layerId")
        if lid not in COPPER_LAYERS:
            continue
        lname = COPPER_LAYERS[lid]
        net = b.get("netName") or "<unassigned>"
        x1, y1 = float(b["startX"]) * MIL_TO_MM, -float(b["startY"]) * MIL_TO_MM
        x2, y2 = float(b["endX"]) * MIL_TO_MM, -float(b["endY"]) * MIL_TO_MM
        w_mm = float(b["width"]) * MIL_TO_MM
        seg_len = math.hypot(x2 - x1, y2 - y1)

        raw_net_layer_widths[(net, lname)].append(w_mm)
        raw_net_layer_lens[(net, lname)] += seg_len

        if net in diff_nets:
            diff_segs[net][lid].append((x1, y1, x2, y2))
            diff_len_mm[net] += seg_len
            diff_layers[net].add(lid)

    for _, b in pcb.iter_type("ARC"):
        lid = b.get("layerId")
        if lid not in COPPER_LAYERS:
            continue
        lname = COPPER_LAYERS[lid]
        net = b.get("netName") or "<unassigned>"
        w_mm = float(b.get("width", 0)) * MIL_TO_MM
        raw_net_layer_widths[(net, lname)].append(w_mm)
        # Approximate arc length if radius/angles present
        sx, sy = float(b.get("startX", 0)) * MIL_TO_MM, -float(b.get("startY", 0)) * MIL_TO_MM
        ex, ey = float(b.get("endX", 0)) * MIL_TO_MM, -float(b.get("endY", 0)) * MIL_TO_MM
        chord = math.hypot(ex - sx, ey - sy)
        raw_net_layer_lens[(net, lname)] += chord
        if net in diff_nets:
            diff_len_mm[net] += chord
            diff_layers[net].add(lid)

    for (net, lname), widths in sorted(raw_net_layer_widths.items()):
        net_layer_stats[net][lname] = {
            "segments": len(widths),
            "min_width_mm": round(min(widths), 3),
            "max_width_mm": round(max(widths), 3),
            "total_length_mm": round(raw_net_layer_lens[(net, lname)], 3),
        }

    # 6. High-speed differential pair summary
    diff_pair_summary = []
    for pair_name, p_net, n_net in DIFF_PAIRS:
        p_len = diff_len_mm[p_net]
        n_len = diff_len_mm[n_net]
        diff_pair_summary.append({
            "pair": pair_name,
            "p_length_mm": round(p_len, 6),
            "n_length_mm": round(n_len, 6),
            "skew_mm": round(abs(p_len - n_len), 6),
            "p_vias": via_by_net.get(p_net, 0),
            "n_vias": via_by_net.get(n_net, 0),
            "p_layers": sorted(diff_layers[p_net]),
            "n_layers": sorted(diff_layers[n_net]),
            "same_layer_sep_gt_0p65mm_mm": _compute_separation_mm(diff_segs[p_net], diff_segs[n_net]),
        })

    return {
        "schema_version": 4,
        "board": pcb_path.name,
        "primitive_counts": primitive_counts,
        "board_outline": _extract_outline(pcb),
        "pours": pours,
        "via_summary": {
            "total": sum(via_by_net.values()),
            "by_size": dict(sorted(via_by_size.items())),
            "by_net": dict(sorted(via_by_net.items())),
        },
        "vias": vias,
        "components": components,
        "net_copper_summary": {net: dict(sorted(layers.items())) for net, layers in sorted(net_layer_stats.items())},
        "diff_pairs": diff_pair_summary,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify or update full-surface physical board facts snapshot.")
    parser.add_argument("pcb", nargs="?", type=Path, default=NATIVE_PCB, help="Path to .epcb2")
    parser.add_argument("--snapshot", type=Path, default=SNAPSHOT_PATH, help="Path to snapshot JSON")
    parser.add_argument("--update", action="store_true", help="Write live facts into snapshot JSON")
    args = parser.parse_args()

    live = extract_board_facts(args.pcb)
    live_text = json.dumps(live, indent=2, ensure_ascii=False) + "\n"

    if args.update:
        args.snapshot.parent.mkdir(parents=True, exist_ok=True)
        args.snapshot.write_text(live_text, encoding="utf-8")
        print(f"Updated {args.snapshot} from {args.pcb.name} ({len(live['components'])} components, {live['via_summary']['total']} vias, {len(live['net_copper_summary'])} copper nets).")
        return 0

    if not args.snapshot.is_file():
        print(f"FAIL: snapshot missing at {args.snapshot}. Run `python3 tools/audit_board_facts.py --update`.", file=sys.stderr)
        return 1

    expected_text = args.snapshot.read_text(encoding="utf-8")
    if live_text != expected_text:
        print("# Board Facts Snapshot Audit\n")
        print("Result: **FAIL** — live PCB physical facts drifted from docs/board_facts.json.\n")
        diff = list(difflib.unified_diff(
            expected_text.splitlines(),
            live_text.splitlines(),
            fromfile=str(args.snapshot),
            tofile=f"live:{args.pcb.name}",
            lineterm="",
        ))
        for line in diff[:120]:
            print(line)
        if len(diff) > 120:
            print(f"... ({len(diff) - 120} more diff lines truncated)")
        return 1

    print(
        f"audit_board_facts: PASS ({len(live['components'])} components, "
        f"{live['via_summary']['total']} vias, {len(live['net_copper_summary'])} copper nets, "
        f"{len(live['diff_pairs'])} diff pairs, {live['primitive_counts']['TEARDROP']} teardrops — 0 drift vs {args.snapshot.name})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
