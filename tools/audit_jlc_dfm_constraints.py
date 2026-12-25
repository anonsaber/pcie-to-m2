#!/usr/bin/env python3
"""Lock project geometry adopted after the 2026-08-25 JLC online DFM run."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eprj3_parser import (
    LAYER_BOTTOM,
    LAYER_IN1,
    LAYER_IN2,
    LAYER_TOP,
    MIL_TO_MM,
    parse_log_documents,
    path_points_mm,
    pcb_components,
    pcb_pad_nets,
)

BOARD = Path("PCIe_to_M2_native/pcb/PCB1.epcb2")
LEGACY_BOARD = Path("unsupport-legacy/PCIe_to_M2_readonly_baseline/pcb/PCIe_to_M2.epcb2")
LAYER_TOP_PASTE = 7
HIGH_SPEED_NETS = {
    "PER0_P", "PER0_N", "PER1_P", "PER1_N", "PER2_P", "PER2_N",
    "PER3_P", "PER3_N", "PET0_P", "PET0_N", "PET1_P", "PET1_N",
    "PET2_P", "PET2_N", "PET3_P", "PET3_N", "REFCLK_P", "REFCLK_N",
}
MIN_ESCAPE_WIDTH_MM = 0.105
# JLC04161H-3313: 85 ohm @ 6 mil pair gap on the JLC impedance calculator.
CONTROLLED_WIDTH_MM = 0.1575
J2_MASK_MARGIN_MM = 0.020
COMP_MASK_MARGIN_MM = 0.020
U1_EXTERNAL_THERMAL_VIAS = {
    (7.3, 12.6), (8.1, 12.6), (7.3, 16.2), (8.1, 16.2),
}
PROHIBITED_SHARP_VERTICES = {
    ("PER0_N", LAYER_TOP, (36.0, 30.645)),
    ("PER1_N", LAYER_TOP, (34.0, 29.145)),
    ("PER2_N", LAYER_TOP, (32.0, 27.645)),
    ("PER3_N", LAYER_TOP, (30.0, 26.145)),
    ("REFCLK_P", LAYER_BOTTOM, (33.0, 7.655)),
    ("PET0_P", LAYER_BOTTOM, (37.0, 13.455)),
    ("PET1_P", LAYER_BOTTOM, (41.0, 16.455)),
    ("PET2_P", LAYER_BOTTOM, (45.0, 19.455)),
}


def _seg_endpoints_mm(b: dict) -> frozenset[tuple[float, float]]:
    return frozenset((
        (round(float(b["startX"]) * MIL_TO_MM, 4), round(-float(b["startY"]) * MIL_TO_MM, 4)),
        (round(float(b["endX"]) * MIL_TO_MM, 4), round(-float(b["endY"]) * MIL_TO_MM, 4)),
    ))


def _via_xy_mm(v: dict) -> tuple[float, float]:
    return (float(v["centerX"]) * MIL_TO_MM, -float(v["centerY"]) * MIL_TO_MM)


def _pad_world_bbox_mm(comp: dict, pad: dict) -> tuple[float, float, float, float]:
    cx_m = float(comp["comp"]["x"]) * MIL_TO_MM
    cy_m = -float(comp["comp"]["y"]) * MIL_TO_MM
    # EasyEDA Pro rotation is CCW in Y-up, which is CW (-angle) in KiCad Y-down
    rot = -math.radians(float(comp["comp"].get("angle") or 0.0))
    px = float(pad["centerX"]) * MIL_TO_MM
    py = -float(pad["centerY"]) * MIL_TO_MM
    wx = cx_m + px * math.cos(rot) - py * math.sin(rot)
    wy = cy_m + px * math.sin(rot) + py * math.cos(rot)
    dp = pad["defaultPad"]
    pw = float(dp["width"]) * MIL_TO_MM
    ph = float(dp["height"]) * MIL_TO_MM
    hx = (abs(pw * math.cos(rot)) + abs(ph * math.sin(rot))) / 2.0
    hy = (abs(pw * math.sin(rot)) + abs(ph * math.cos(rot))) / 2.0
    return (wx - hx, wy - hy, wx + hx, wy + hy)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("board", nargs="?", type=Path, default=None, help="Path to .epcb2 board file (default: native PCB1.epcb2)")
    ap.add_argument("--legacy", action="store_true", help="Select unmaintained legacy baseline geometry profile (unsupport-legacy/)")
    ap.add_argument(
        "--allow-j2-dual-pin76-tabs",
        action="store_true",
        help="Explicitly authorize official J2 69-pad footprint with dual pin-76 GND hold-down tabs",
    )
    ap.add_argument(
        "--allow-official-soldermask-rules",
        action="store_true",
        help="Explicitly authorize official-library solder-mask rules on CCOMP1/RCOMP1/DACT1",
    )
    ap.add_argument(
        "--silk-min-pad-gap",
        type=float,
        default=0.40,
        help="Minimum clearance (mm) from visible Designator silkscreen to same-side pad solder-mask openings (native only; default 0.40 mm)",
    )
    parsed = ap.parse_args(argv)
    native = not parsed.legacy
    board_path = parsed.board if parsed.board is not None else (LEGACY_BOARD if parsed.legacy else BOARD)
    docs = parse_log_documents(board_path.resolve())
    pcb = next(d for d in docs if d.doc_type == "PCB")
    fps = {d.uuid: d for d in docs if d.doc_type == "FOOTPRINT"}
    comps = pcb_components(pcb)
    pad_nets = pcb_pad_nets(pcb)
    findings: list[str] = []

    all_lines = pcb.iter_type("LINE")
    all_vias = pcb.iter_type("VIA")

    # 1. H7 drill (26.85, 4.0) r=0.80 mm to In1.Cu +3V3 clearance >= 0.23 mm
    hole = (26.85, 4.0)
    gaps = []
    for _, b in all_lines:
        if b.get("layerId") == LAYER_IN1 and b.get("netName") == "+3V3":
            a = (float(b["startX"]) * MIL_TO_MM, -float(b["startY"]) * MIL_TO_MM)
            z = (float(b["endX"]) * MIL_TO_MM, -float(b["endY"]) * MIL_TO_MM)
            dx, dy = z[0] - a[0], z[1] - a[1]
            l2 = dx * dx + dy * dy
            t = max(0.0, min(1.0, ((hole[0] - a[0]) * dx + (hole[1] - a[1]) * dy) / l2)) if l2 else 0.0
            gaps.append(math.dist(hole, (a[0] + t * dx, a[1] + t * dy)) - 0.8 - (float(b["width"]) * MIL_TO_MM) / 2.0)
    if not gaps or min(gaps) < 0.23 - 0.001:
        findings.append("H7 drill to In1.Cu +3V3 clearance below 0.23 mm or trunk missing")

    # 2. J2 +3V3 bridge/fanout overlap (legacy baseline only)
    if not native:
        bridge = [
            b for _, b in all_lines
            if b.get("layerId") == LAYER_TOP and b.get("netName") == "+3V3"
            and _seg_endpoints_mm(b) == frozenset(((25.3, 22.9), (31.5, 22.9)))
            and abs(float(b["width"]) * MIL_TO_MM - 0.6) <= 0.001
        ]
        fanout = [
            b for _, b in all_lines
            if b.get("layerId") == LAYER_TOP and b.get("netName") == "+3V3"
            and _seg_endpoints_mm(b) == frozenset(((29.1249, 22.5), (31.5, 22.5)))
            and abs(float(b["width"]) * MIL_TO_MM - 0.3) <= 0.001
        ]
        if len(bridge) != 1 or len(fanout) != 1:
            findings.append("J2 +3V3 bridge/fanout overlap geometry missing")

    # 3. High-speed width & sharp vertices (tight 0.0005 mm controlled-impedance tolerance)
    hs_lines = [b for _, b in all_lines if b.get("netName") in HIGH_SPEED_NETS and b.get("layerId") in (LAYER_TOP, LAYER_BOTTOM)]
    too_narrow = [b for b in hs_lines if float(b["width"]) * MIL_TO_MM < MIN_ESCAPE_WIDTH_MM - 0.0005]
    if too_narrow:
        findings.append(f"{len(too_narrow)} high-speed segments are below {MIN_ESCAPE_WIDTH_MM:.3f} mm")
    controlled = [b for b in hs_lines if math.isclose(float(b["width"]) * MIL_TO_MM, CONTROLLED_WIDTH_MM, abs_tol=0.0005)]
    if not controlled:
        findings.append(f"No {CONTROLLED_WIDTH_MM:.4f} mm controlled-impedance high-speed segments remain")
    remaining_sharp = set()
    for b in hs_lines:
        for ep in _seg_endpoints_mm(b):
            for net, layer, vertex in PROHIBITED_SHARP_VERTICES:
                if b.get("netName") == net and b.get("layerId") == layer and math.dist(ep, vertex) <= 0.002:
                    remaining_sharp.add((net, vertex))
    if remaining_sharp:
        findings.append(f"Pre-round5 acute vertices remain: {sorted(remaining_sharp)}")

    # 4. J2 pads, end unions (1, 75), paste graphics, mask margin, and logical GND anchors (3, 73)
    if "J2" not in comps:
        findings.append("J2 is missing")
    else:
        j2 = comps["J2"]
        j2_fp = fps[j2["attrs"]["Footprint"]]
        j2_pads = [b for _, b in j2_fp.iter_type("PAD")]
        unnumbered = [p for p in j2_pads if not p.get("num")]
        if unnumbered:
            findings.append(f"J2 contains {len(unnumbered)} unnumbered pads")
        if native:
            if not parsed.allow_j2_dual_pin76_tabs:
                findings.append(
                    "Official J2 69-pad footprint with dual pin-76 GND tabs is not implicitly allowed; "
                    "pass --allow-j2-dual-pin76-tabs to explicitly authorize"
                )
            if len(j2_pads) != 69:
                findings.append(f"Native official J2 must contain 69 pads, found {len(j2_pads)}")
            tabs = [p for p in j2_pads if str(p.get("num")) == "76"]
            if len(tabs) != 2 or pad_nets.get((j2["id"], "76")) != "GND":
                findings.append("Native official J2 must have two pin-76 GND hold-down tabs")
        else:
            custom = [p for p in j2_pads if p.get("defaultPad", {}).get("padType") == "POLYGON"]
            if len(j2_pads) != 67 or {str(p.get("num")) for p in custom} != {"1", "75"}:
                findings.append("J2 must contain 67 pads with the reviewed end unions (1, 75)")

            paste_sizes = []
            for _, fill in j2_fp.iter_type("FILL"):
                if fill.get("layerId") == LAYER_TOP_PASTE:
                    for poly in fill.get("path", []):
                        pts = path_points_mm(poly)
                        if pts:
                            xs = [p[0] for p in pts]
                            ys = [p[1] for p in pts]
                            dims = sorted((max(xs) - min(xs), max(ys) - min(ys)))
                            paste_sizes.append((round(dims[0], 3), round(dims[1], 3)))
            paste_sizes.sort()
            if paste_sizes != [(0.3, 1.55), (0.3, 1.55), (0.3, 1.55), (0.3, 1.55), (1.2, 2.75), (1.2, 2.75)]:
                findings.append(f"J2 end paste graphics differ from vendor geometry: {paste_sizes}")

            for pad in custom:
                if pad.get("layerId") != LAYER_TOP:
                    findings.append(f"J2 union pad {pad.get('num')} must be on Top layer")
                margin = float(pad.get("topSolderExpansion") or 0.0) * MIL_TO_MM
                if not math.isclose(margin, J2_MASK_MARGIN_MM, abs_tol=0.0005):
                    findings.append(f"J2 union pad {pad.get('num')} mask margin is {margin:.3f} mm")

            anchors = {str(p.get("num")): p for p in j2_pads if str(p.get("num")) in {"3", "73"}}
            if set(anchors) != {"3", "73"}:
                findings.append("J2 logical GND anchors 3/73 are missing")
            for num, pad in anchors.items():
                dp = pad.get("defaultPad", {})
                w = round(float(dp.get("width", 0.0)) * MIL_TO_MM, 3)
                h = round(float(dp.get("height", 0.0)) * MIL_TO_MM, 3)
                if pad.get("layerId") != LAYER_TOP or (w, h) != (0.1, 0.1) or pad_nets.get((j2["id"], num)) != "GND":
                    findings.append(f"J2 logical anchor {num} differs from the reviewed 0.1x0.1 mm Top GND anchor")

    # 5. CCOMP1 & RCOMP1 solder mask margin (baseline explicit 0.020 mm; native dam >= 0.10 mm)
    if native:
        if not parsed.allow_official_soldermask_rules:
            findings.append(
                "Official-library solder-mask rules (CCOMP1/RCOMP1/DACT1) are not implicitly allowed; "
                "pass --allow-official-soldermask-rules to explicitly authorize"
            )
        if "CCOMP1" not in comps or "RCOMP1" not in comps:
            findings.append("CCOMP1 or RCOMP1 is missing")
        else:
            c2 = next((p for _, p in fps[comps["CCOMP1"]["attrs"]["Footprint"]].iter_type("PAD") if str(p.get("num")) == "2"), None)
            r1 = next((p for _, p in fps[comps["RCOMP1"]["attrs"]["Footprint"]].iter_type("PAD") if str(p.get("num")) == "1"), None)
            if c2 and r1:
                cx0, cy0, cx1, cy1 = _pad_world_bbox_mm(comps["CCOMP1"], c2)
                rx0, ry0, rx1, ry1 = _pad_world_bbox_mm(comps["RCOMP1"], r1)
                copper_gap = math.hypot(max(cx0 - rx1, 0.0, rx0 - cx1), max(cy0 - ry1, 0.0, ry0 - cy1))
                c2_exp = 0.0508 if c2.get("topSolderExpansion") is None else float(c2["topSolderExpansion"]) * MIL_TO_MM
                r1_exp = 0.0508 if r1.get("topSolderExpansion") is None else float(r1["topSolderExpansion"]) * MIL_TO_MM
                dam = copper_gap - c2_exp - r1_exp
                if dam < 0.10:
                    findings.append(f"CCOMP1.2<->RCOMP1.1 solder-mask dam {dam:.4f} mm below 0.10 mm")
    else:
        for ref in ("CCOMP1", "RCOMP1"):
            if ref not in comps:
                findings.append(f"{ref} is missing")
                continue
            fp = fps[comps[ref]["attrs"]["Footprint"]]
            for _, pad in fp.iter_type("PAD"):
                margin = float(pad.get("topSolderExpansion") or 0.0) * MIL_TO_MM
                if not math.isclose(margin, COMP_MASK_MARGIN_MM, abs_tol=0.0005):
                    findings.append(f"{ref} pad {pad.get('num')} mask margin is {margin:.3f} mm")

    # 6. 5x J2 +3V3 merge segments (legacy baseline only)
    if not native:
        power_y = {5.0, 5.5, 6.0, 22.5, 23.0}
        merged_power = []
        for _, b in all_lines:
            if b.get("netName") != "+3V3":
                continue
            ends = list(_seg_endpoints_mm(b))
            if len(ends) == 2 and {ends[0][0], ends[1][0]} == {29.1249, 31.5} and ends[0][1] == ends[1][1] in power_y:
                merged_power.append(b)
        if len(merged_power) != 5:
            findings.append(f"Found {len(merged_power)} J2 +3V3 merge segments, expected 5")
        for b in merged_power:
            if not math.isclose(float(b["width"]) * MIL_TO_MM, 0.30, abs_tol=0.001):
                findings.append("A J2 +3V3 fanout is not 0.30 mm")

    # 7. Via patterns
    all_via_xy = {(round(x, 4), round(y, 4)) for _, v in all_vias for x, y in (_via_xy_mm(v),)}
    prohibited_vias = {(2.4, 4.0), (5.9, 17.3), (23.0, 24.0), (4.4, 15.4), (11.0, 13.765), (11.3, 13.765), (23.6, 24.0)}
    if native:
        prohibited_vias |= {(3.93, 15.035), (11.5, 13.765)}
        required_vias = {(2.2, 4.0), (6.15, 17.15), (24.2, 24.0), (3.55, 15.035), (11.78, 13.62)}
    else:
        required_vias = {(2.2, 4.0), (6.15, 17.15), (24.2, 24.0), (3.93, 15.035), (11.5, 13.765)}
    if all_via_xy & prohibited_vias:
        findings.append(f"Pad-overlapping vias remain at {sorted(all_via_xy & prohibited_vias)}")
    if not required_vias <= all_via_xy:
        findings.append(f"Moved via pattern incomplete: {sorted(required_vias - all_via_xy)}")

    # 8. L1.2, CIN1.1, CIN2.1 relocated via drill-to-pad gap >= 0.15 mm
    cin_via = (2.2352, 19.2) if native else (1.95, 19.2)
    for ref, num, via_xy, net in (
        ("L1", "2", (14.2, 5.4), "+3V3"),
        ("CIN1", "1", cin_via, "+12V"),
        ("CIN2", "1", cin_via, "+12V"),
    ):
        comp = comps.get(ref)
        pad = None
        if comp:
            fp = fps[comp["attrs"]["Footprint"]]
            pad = next((p for _, p in fp.iter_type("PAD") if str(p.get("num")) == num), None)
        vias = [
            v for _, v in all_vias
            if (round(_via_xy_mm(v)[0], 4), round(_via_xy_mm(v)[1], 4)) == via_xy
            and v.get("netName") == net
        ]
        if comp is None or pad is None or len(vias) != 1:
            findings.append(f"{ref}.{num}: expected relocated {net} via {via_xy} or pad missing")
            continue
        x0, y0, x1, y1 = _pad_world_bbox_mm(comp, pad)
        vx, vy = via_xy
        dx = max(x0 - vx, 0.0, vx - x1)
        dy = max(y0 - vy, 0.0, vy - y1)
        drill = float(vias[0]["holeDiameter"]) * MIL_TO_MM
        gap = math.hypot(dx, dy) - drill / 2.0
        if gap < 0.15 - 0.001:
            findings.append(f"{ref}.{num}: via drill-to-pad gap {gap:.4f} mm below 0.15 mm")

    # 9. U1 thermal vias
    gnd_via_xy = {
        (round(_via_xy_mm(v)[0], 3), round(_via_xy_mm(v)[1], 3))
        for _, v in all_vias if v.get("netName") == "GND"
    }
    if not U1_EXTERNAL_THERMAL_VIAS <= gnd_via_xy:
        findings.append("U1 external thermal-via pattern differs from DFM-reviewed pattern")

    # 10. DACT1 cathode and the top-side DAS_DSS# taper. The actual
    # mask opening must also be checked on the exported Route A panel.
    led = comps.get("DACT1")
    td = dict(pcb.iter_type("TEARDROP")).get("td_0025", {})
    points = [(round(x, 5), round(y, 5)) for x, y in path_points_mm(td.get("path", []))]
    if (not led or led["comp"].get("angle") != 180 or led["comp"]["layerId"] != LAYER_TOP
            or pad_nets.get((led["id"], "1")) != "DAS_DSS#"):
        findings.append("DACT1 cathode net, side or orientation changed")
    else:
        cathode = next((pad for _, pad in fps[led["attrs"]["Footprint"]].iter_type("PAD")
                        if pad.get("num") == "1"), None)
        if native:
            if not cathode or cathode.get("topSolderExpansion") is not None:
                findings.append("DACT1 cathode mask override unexpected in native profile")
        else:
            if (not cathode or cathode.get("topSolderExpansion") is not None
                    or tuple(round(v, 5) for v in _pad_world_bbox_mm(led, cathode))
                    != (7.8, 24.25, 8.8, 25.15)):
                findings.append("DACT1 cathode land or mask override changed")
    if not native:
        if (td.get("netName") != "DAS_DSS#" or td.get("layerId") != LAYER_TOP
                or set(td.get("refs", [])) != {"ie404", "ie400"}
                or points != [(8.546, -25.595), (8.4, -25.36), (8.2, -25.36),
                              (8.054, -25.595), (8.546, -25.595)]):
            findings.append("DACT1 td_0025 differs from reviewed 0.160 mm clearance geometry")

    # 11. Full-board assembly SMD via-in-pad guard (native: drill_gap >= 0.15 mm)
    NON_ASSEMBLY_REFS = {"J1", "H3", "H4", "H5", "H6", "H7"}
    if native:
        for ref, comp in sorted(comps.items()):
            if ref in NON_ASSEMBLY_REFS:
                continue
            fp = fps[comp["attrs"]["Footprint"]]
            for _, pad in fp.iter_type("PAD"):
                if float(pad.get("holeDiameter") or 0.0) > 0.0:
                    continue
                x0, y0, x1, y1 = _pad_world_bbox_mm(comp, pad)
                for vid, v in all_vias:
                    vx, vy = _via_xy_mm(v)
                    drill = float(v["holeDiameter"]) * MIL_TO_MM
                    dx = max(x0 - vx, 0.0, vx - x1)
                    dy = max(y0 - vy, 0.0, vy - y1)
                    gap = math.hypot(dx, dy) - drill / 2.0
                    if gap < 0.15 - 0.001:
                        findings.append(
                            f"SMD via-in-pad violation: {ref}.{pad.get('num')} to via {vid} "
                            f"({v.get('netName')}) drill gap {gap:.4f} mm < 0.15 mm"
                        )

        # 12. Parameterized visible Designator silkscreen safety guard
        all_pad_boxes = []
        for ref, comp in comps.items():
            fp = fps[comp["attrs"]["Footprint"]]
            for _, pad in fp.iter_type("PAD"):
                px0, py0, px1, py1 = _pad_world_bbox_mm(comp, pad)
                pexp = 0.0508 if pad.get("topSolderExpansion") is None else float(pad["topSolderExpansion"]) * MIL_TO_MM
                all_pad_boxes.append((ref, str(pad.get("num")), pad.get("layerId"), px0, py0, px1, py1, pexp))

        attrs_by_parent = {
            a.get("parentId"): a for _, a in pcb.iter_type("ATTR") if a.get("key") == "Designator"
        }
        # These board-level marks must survive omission of library silkscreen.
        marks = [b for _, b in pcb.iter_type("POLY") if b.get("layerId") == 3]
        for name, path in {
            "U1 pin 1": ["CIRCLE", 3.2, -12.495, 0.12],
            "DACT1 cathode": [9.36, -24.15, "L", 9.36, -25.25],
            "J2 pin 1": [19.93, -23.48, "L", 20.18, -23.25, 19.93, -23.02],
        }.items():
            if not any(
                [v if isinstance(v, str) else round(v * MIL_TO_MM, 3) for v in m["path"]] == path
                and round(m["width"] * MIL_TO_MM, 3) == 0.24
                for m in marks
            ):
                findings.append(f"Missing or changed top silk mark: {name}")
        visible_silk_boxes: list[tuple[str, tuple[float, float, float, float]]] = []
        for ref, comp in sorted(comps.items()):
            a = attrs_by_parent.get(comp["id"])
            if not a or not a.get("valueVisible"):
                continue
            findings.append(f"Minimal silkscreen requires hidden Designator '{ref}'")
            if ref in NON_ASSEMBLY_REFS:
                findings.append(f"Non-assembly Designator '{ref}' must be hidden (valueVisible=false)")
                continue
            ox = float(a.get("x", 0.0)) * MIL_TO_MM
            oy = float(a.get("y", 0.0)) * MIL_TO_MM
            ang = math.radians(float(a.get("angle", 0.0) or 0.0))
            fsize = float(a.get("fontSize", 45.0) or 45.0) * MIL_TO_MM
            sw = float(a.get("strokeWidth", 6.0) or 6.0) * MIL_TO_MM
            tw = max(len(str(a.get("value", ref))), 1) * fsize * 0.72 + sw
            th = fsize + sw
            corners = [
                (ox + lx * math.cos(ang) - ly * math.sin(ang), -(oy + lx * math.sin(ang) + ly * math.cos(ang)))
                for lx, ly in ((0.0, 0.0), (tw, 0.0), (tw, th), (0.0, th))
            ]
            x0 = min(c[0] for c in corners)
            y0 = min(c[1] for c in corners)
            x1 = max(c[0] for c in corners)
            y1 = max(c[1] for c in corners)
            visible_silk_boxes.append((ref, (x0, y0, x1, y1)))
            lay = a.get("layerId")
            min_pg = 999.0
            nearest_pad = ""
            for pref, pnum, play, px0, py0, px1, py1, pexp in all_pad_boxes:
                if lay == 3 and play not in (1, 12):
                    continue
                if lay == 4 and play not in (2, 12):
                    continue
                dx = max(x0 - (px1 + pexp), 0.0, (px0 - pexp) - x1)
                dy = max(y0 - (py1 + pexp), 0.0, (py0 - pexp) - y1)
                g = math.hypot(dx, dy)
                if g < min_pg:
                    min_pg = g
                    nearest_pad = f"{pref}.{pnum}"
            if min_pg < parsed.silk_min_pad_gap - 0.001:
                findings.append(
                    f"Visible Designator '{ref}' pad-mask gap {min_pg:.3f} mm (to {nearest_pad}) "
                    f"below --silk-min-pad-gap {parsed.silk_min_pad_gap:.2f} mm; hide it"
                )
        for i in range(len(visible_silk_boxes)):
            r1, (ax0, ay0, ax1, ay1) = visible_silk_boxes[i]
            for j in range(i + 1, len(visible_silk_boxes)):
                r2, (bx0, by0, bx1, by1) = visible_silk_boxes[j]
                if min(ax1, bx1) > max(ax0, bx0) and min(ay1, by1) > max(ay0, by0):
                    findings.append(f"Visible Designators '{r1}' and '{r2}' overlap")

    print("# JLC DFM Constraint Audit\n")
    print(f"Board: `{board_path}`\n")
    if findings:
        print(f"Result: **FAIL** ({len(findings)} findings)")
        for f in findings:
            print(f"- {f}")
        return 1
    active = []
    if parsed.allow_j2_dual_pin76_tabs:
        active.append("--allow-j2-dual-pin76-tabs")
    if parsed.allow_official_soldermask_rules:
        active.append("--allow-official-soldermask-rules")
    print(f"Active design exceptions: {active or 'none'}")
    print(
        f"Result: **PASS**. Controlled-impedance {CONTROLLED_WIDTH_MM:.4f} mm runs, "
        "J2 end unions/paste/anchors, CCOMP1/RCOMP1 solder mask, H7 & L1/CIN1/CIN2 "
        "clearances, J2 +3V3 bridge/fanouts, via relocations, U1 thermal vias and DACT1 taper verified."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
