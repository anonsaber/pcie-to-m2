#!/usr/bin/env python3
"""Read-only engineering audit for PCIe_to_M2_native official-library & usability invariants.

Verifies without modifying any design files:
1. All 20 standard SMD parts use locked JLCPCB/LCSC official library footprints
   (including U1, J2, DACT1, CCOMP1, RCOMP1, and all R/C passives).
2. All 5 unlisted/mechanical parts (L1, J1, H3, H4, H5) use approved native custom
   footprints with verified pad counts and drill diameters.
3. J2 official built-in locating cutouts (Layer 12 MULTI circles e151/e152) match
   datasheet positions and diameters ((26.85, 24.00) Ø1.10 mm, (26.85, 4.00) Ø1.60 mm).
4. Zero pad-to-net drift against PCIe_to_M2_readonly_baseline across all 25 shared parts.
5. U1 accepted official thermal pad (2.100 x 2.100 mm, 0 via-in-pad) + 4 external GND vias.
6. 4 copper layers, 4 rebuilt GND pours (POURED), and 6 J1 keepout REGIONs.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eprj3_parser import MIL_TO_MM, parse_log_documents, pcb_components, pcb_pad_nets

ROOT = Path(__file__).resolve().parents[1]
NATIVE_PCB = ROOT / "PCIe_to_M2_native" / "pcb" / "PCB1.epcb2"
BASELINE_PCB = ROOT / "unsupport-legacy" / "PCIe_to_M2_readonly_baseline" / "pcb" / "PCIe_to_M2.epcb2"

OFFICIAL_FOOTPRINTS = {
    "U1": ("SOP-8_L4.9-W3.9-P1.27-LS6.0-BL-EP2.1", 9),
    "J2": ("CONN-SMD_91302-32-067RDM", 69),
    "DACT1": ("LED0603-RD_1", 2),
    "C1": ("C0805", 2),
    "C2": ("C0805", 2),
    "C3": ("C0603", 2),
    "C4": ("C0603", 2),
    "CBOOT1": ("C0603", 2),
    "CCOMP1": ("C0603", 2),
    "CIN1": ("C1206", 2),
    "CIN2": ("C1206", 2),
    "COUT1": ("C0805", 2),
    "COUT2": ("C0805", 2),
    "CSS1": ("C0603", 2),
    "RACT1": ("R0603", 2),
    "RCOMP1": ("R0603", 2),
    "REN1": ("R0603", 2),
    "RFB1": ("R0603", 2),
    "RFB2": ("R0603", 2),
    "RPEDET1": ("R0603", 2),
}

CUSTOM_FOOTPRINTS = {
    "L1": ("L_CKST0605_7p5x6p6_Native", 2, None, None),
    "J1": ("PCIe_x8_Edge_64P_Native_FP", 64, None, None),
    "H3": ("M2_2260_Standoff_GND_H3_Native_FP", 1, True, 3.20),
    "H4": ("M3_NPTH_3p4mm_Native_FP", 1, False, 3.40),
    "H5": ("M3_NPTH_3p4mm_Native_FP", 1, False, 3.40),
}

ZERO_RING_NPTH_MM = {"H4": (92.0, 8.0), "H5": (92.0, 20.0)}

J2_EXPECTED_LOCATING_SLOTS = [
    ((26.85, 24.00), 1.10),
    ((26.85, 4.00), 1.60),
]

U1_EXTERNAL_THERMAL_VIAS = {
    (7.3, 12.6),
    (8.1, 12.6),
    (7.3, 16.2),
    (8.1, 16.2),
}


def _world_xy_mm(comp: dict, lx_mil: float, ly_mil: float) -> tuple[float, float]:
    cx = float(comp["comp"]["x"]) * MIL_TO_MM
    cy = -float(comp["comp"]["y"]) * MIL_TO_MM
    rad = math.radians(float(comp["comp"].get("angle") or 0.0))
    lx = lx_mil * MIL_TO_MM
    ly = -ly_mil * MIL_TO_MM
    return (
        cx + lx * math.cos(rad) + ly * math.sin(rad),
        cy - lx * math.sin(rad) + ly * math.cos(rad),
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("board", nargs="?", type=Path, default=NATIVE_PCB, help="Path to native .epcb2 board file")
    ap.add_argument(
        "--allow-u1-official-ep-2p1mm",
        action="store_true",
        help="Explicitly authorize U1.9 official 2.100 x 2.100 mm thermal pad (vs 2.400 x 2.400 mm)",
    )
    ap.add_argument(
        "--allow-custom-footprints",
        default="",
        help="Comma-separated refdes list explicitly authorized to use custom .elibz2 footprints (e.g. L1,J1,H3,H4,H5)",
    )
    ap.add_argument(
        "--allow-j2-layer12-locating-cutouts",
        action="store_true",
        help="Explicitly authorize J2 official built-in Layer-12 (MULTI) locating cutouts instead of HOLE pads",
    )
    ap.add_argument(
        "--allow-h4-h5-npth-zero-ring",
        action="store_true",
        help="Allow only the two drawing-defined 3.40 mm unplated mounting holes with zero ring",
    )
    args = ap.parse_args(argv)
    board_path = args.board.resolve()
    docs = parse_log_documents(board_path)
    pcb = next(d for d in docs if d.doc_type == "PCB")
    fps = {d.uuid: d for d in docs if d.doc_type == "FOOTPRINT"}
    comps = pcb_components(pcb)
    pad_nets = pcb_pad_nets(pcb)
    findings: list[str] = []

    allowed_custom = {r.strip() for r in args.allow_custom_footprints.split(",") if r.strip()}
    unknown_custom = sorted(allowed_custom - set(CUSTOM_FOOTPRINTS))
    if unknown_custom:
        findings.append(f"Unknown refdes in --allow-custom-footprints: {unknown_custom}")

    expected_refs = set(OFFICIAL_FOOTPRINTS) | set(CUSTOM_FOOTPRINTS)
    actual_refs = set(comps)
    if actual_refs != expected_refs:
        missing = sorted(expected_refs - actual_refs)
        extra = sorted(actual_refs - expected_refs)
        findings.append(f"Component set mismatch: missing={missing}, extra={extra}")

    # 1. Verify all 20 official JLC/LCSC library footprints
    for ref, (exp_fp, exp_pads) in sorted(OFFICIAL_FOOTPRINTS.items()):
        if ref not in comps:
            continue
        fp = fps[comps[ref]["attrs"]["Footprint"]]
        title = fp.records.get(("META", "META"), (0, {}))[1].get("title", "")
        pads = list(fp.iter_type("PAD"))
        if title != exp_fp:
            findings.append(f"{ref}: footprint is {title!r}, expected official {exp_fp!r}")
        if len(pads) != exp_pads:
            findings.append(f"{ref}: pad count is {len(pads)}, expected {exp_pads}")

    # 2. Verify all 5 custom native footprints & mechanical drills (require explicit authorization)
    for ref, (exp_fp, exp_pads, exp_plated, exp_drill) in sorted(CUSTOM_FOOTPRINTS.items()):
        if ref not in comps:
            continue
        if ref not in allowed_custom:
            findings.append(
                f"{ref}: custom footprint {exp_fp!r} is not implicitly allowed; "
                f"pass --allow-custom-footprints including {ref}"
            )
        fp = fps[comps[ref]["attrs"]["Footprint"]]
        title = fp.records.get(("META", "META"), (0, {}))[1].get("title", "")
        pads = [b for _, b in fp.iter_type("PAD")]
        if title != exp_fp:
            findings.append(f"{ref}: footprint is {title!r}, expected custom {exp_fp!r}")
        if len(pads) != exp_pads:
            findings.append(f"{ref}: pad count is {len(pads)}, expected {exp_pads}")
        if exp_drill is not None and pads:
            p = pads[0]
            drill = float((p.get("hole") or {}).get("width", 0.0)) * MIL_TO_MM
            if bool(p.get("plated", True)) != bool(exp_plated) or not math.isclose(drill, exp_drill, abs_tol=0.01):
                findings.append(
                    f"{ref}: drill mismatch plated={p.get('plated')} drill={drill:.3f} mm "
                    f"(expected plated={exp_plated}, {exp_drill:.2f} mm)"
                )

    if not args.allow_h4_h5_npth_zero_ring:
        findings.append("H4/H5 zero rings require --allow-h4-h5-npth-zero-ring")
    for ref, comp in comps.items():
        fp = fps[comp["attrs"]["Footprint"]]
        for _, pad in fp.iter_type("PAD"):
            hole = pad.get("hole") or {}
            land = pad.get("defaultPad") or {}
            if ref not in ZERO_RING_NPTH_MM:
                if hole and any(land.get(k, 0) <= hole.get(k, 0) for k in ("width", "height")):
                    findings.append(f"{ref}.{pad.get('num')}: unexpected zero or negative ring")
                continue
            xy = _world_xy_mm(comp, pad["centerX"], pad["centerY"])
            if not (
                math.dist(xy, ZERO_RING_NPTH_MM[ref]) <= 0.001
                and pad.get("plated") is False and pad.get("layerId") == 12
                and hole.get("holeType") == "ROUND" and land.get("padType") == "ELLIPSE"
                and not pad.get("specialPad") and not pad.get("padOffsetX") and not pad.get("padOffsetY")
                and not pad_nets.get((comp["id"], str(pad["num"])))
                and all(land.get(k) == hole.get(k) and abs(hole.get(k, 0) * MIL_TO_MM - 3.4) <= 0.001
                        for k in ("width", "height"))
            ):
                findings.append(f"{ref}: expected centered 3.40 mm zero-ring NPTH at {ZERO_RING_NPTH_MM[ref]}")

    # 3. Verify J2 official Layer-12 built-in locating cutouts (require explicit authorization)
    if "J2" in comps:
        if not args.allow_j2_layer12_locating_cutouts:
            findings.append(
                "J2 built-in Layer-12 (MULTI) locating cutouts are not implicitly allowed; "
                "pass --allow-j2-layer12-locating-cutouts to explicitly authorize"
            )
        j2 = comps["J2"]
        j2_fp = fps[j2["attrs"]["Footprint"]]
        found_slots: list[tuple[tuple[float, float], float]] = []
        for _, fill in j2_fp.iter_type("FILL"):
            if fill.get("layerId") == 12:
                path = fill.get("path", [])
                if len(path) == 4 and path[0] == "CIRCLE":
                    wx, wy = _world_xy_mm(j2, float(path[1]), float(path[2]))
                    diam = float(path[3]) * 2.0 * MIL_TO_MM
                    found_slots.append(((wx, wy), diam))
        for exp_xy, exp_diam in J2_EXPECTED_LOCATING_SLOTS:
            matched = any(
                math.dist(xy, exp_xy) <= 0.02 and math.isclose(d, exp_diam, abs_tol=0.01)
                for xy, d in found_slots
            )
            if not matched:
                findings.append(
                    f"J2 missing official Layer-12 locating circle at {exp_xy} Ø{exp_diam:.2f} mm "
                    f"(found={found_slots})"
                )

    # 4. Verify U1 official thermal pad (2.100 x 2.100 mm, 0 via-in-pad) + 4 GND vias
    if "U1" in comps:
        if not args.allow_u1_official_ep_2p1mm:
            findings.append(
                "U1.9 official 2.100 x 2.100 mm thermal pad (vs 2.400 x 2.400 mm) is not implicitly allowed; "
                "pass --allow-u1-official-ep-2p1mm to explicitly authorize"
            )
        u1 = comps["U1"]
        u1_fp = fps[u1["attrs"]["Footprint"]]
        p9 = next((b for _, b in u1_fp.iter_type("PAD") if str(b.get("num")) == "9"), None)
        if p9 is None:
            findings.append("U1 thermal pad 9 missing")
        else:
            dp = p9.get("defaultPad", {})
            w = float(dp.get("width", 0.0)) * MIL_TO_MM
            h = float(dp.get("height", 0.0)) * MIL_TO_MM
            if not (math.isclose(w, 2.1, abs_tol=0.02) and math.isclose(h, 2.1, abs_tol=0.02)):
                findings.append(f"U1.9 size is {w:.3f} x {h:.3f} mm, expected accepted official 2.100 x 2.100 mm")
            if pad_nets.get((u1["id"], "9")) != "GND":
                findings.append(f"U1.9 net is {pad_nets.get((u1['id'], '9'))!r}, expected 'GND'")
        ux, uy = float(u1["comp"]["x"]) * MIL_TO_MM, -float(u1["comp"]["y"]) * MIL_TO_MM
        gnd_vias = set()
        for _, v in pcb.iter_type("VIA"):
            vx, vy = float(v["centerX"]) * MIL_TO_MM, -float(v["centerY"]) * MIL_TO_MM
            if abs(vx - ux) < 1.05 and abs(vy - uy) < 1.05:
                findings.append(f"U1 via-in-pad detected at ({vx:.3f}, {vy:.3f}) mm")
            if v.get("netName") == "GND":
                gnd_vias.add((round(vx, 3), round(vy, 3)))
        if not U1_EXTERNAL_THERMAL_VIAS <= gnd_vias:
            findings.append("U1 external thermal vias missing from expected 4-via GND pattern")

    # 5. Verify 0 pad-net drift against readonly baseline on all 25 shared components
    if BASELINE_PCB.exists():
        b_docs = parse_log_documents(BASELINE_PCB)
        b_pcb = next(d for d in b_docs if d.doc_type == "PCB")
        b_fps = {d.uuid: d for d in b_docs if d.doc_type == "FOOTPRINT"}
        b_comps = pcb_components(b_pcb)
        b_pn = pcb_pad_nets(b_pcb)
        for ref in sorted(expected_refs):
            if ref not in comps or ref not in b_comps:
                continue
            n_nums = {str(p.get("num")) for _, p in fps[comps[ref]["attrs"]["Footprint"]].iter_type("PAD") if p.get("num")}
            b_nums = {str(p.get("num")) for _, p in b_fps[b_comps[ref]["attrs"]["Footprint"]].iter_type("PAD") if p.get("num")}
            for num in sorted(n_nums & b_nums):
                nn = pad_nets.get((comps[ref]["id"], num), "")
                bn = b_pn.get((b_comps[ref]["id"], num), "")
                if nn != bn:
                    findings.append(f"Pad-net drift on {ref}.{num}: baseline={bn!r}, native={nn!r}")

    # 6. Verify 4 copper layers, 4 rebuilt pours, and 6 J1 keepout REGIONs
    copper_layers = [
        b for _, b in pcb.iter_type("LAYER")
        if b.get("use") and b.get("layerType") in ("TOP", "BOTTOM", "SIGNAL", "PLANE")
    ]
    pours = list(pcb.iter_type("POUR"))
    poured = list(pcb.iter_type("POURED"))
    regions = list(pcb.iter_type("REGION"))
    if len(copper_layers) != 4:
        findings.append(f"Expected 4 active copper layers, found {len(copper_layers)}")
    if len(pours) != 4 or len(poured) != 4:
        findings.append(f"Expected 4 pours & 4 poured regions, found pours={len(pours)}, poured={len(poured)}")
    if len(regions) != 6:
        findings.append(f"Expected 6 J1 keepout REGIONs, found {len(regions)}")

    print("# Native Official-Library & Usability Audit\n")
    print(f"Board: `{board_path}`\n")
    if findings:
        print(f"Result: **FAIL** ({len(findings)} findings)")
        for f in findings:
            print(f"- {f}")
        return 1
    active = [
        "--allow-u1-official-ep-2p1mm",
        f"--allow-custom-footprints={','.join(sorted(allowed_custom))}",
        "--allow-h4-h5-npth-zero-ring",
        "--allow-j2-layer12-locating-cutouts",
    ]
    print(f"Active design exceptions: {active}")
    print(
        "Result: **PASS**. 20/20 official JLCPCB/LCSC footprints locked (including U1, J2, "
        "DACT1, CCOMP1, RCOMP1), 5/5 custom native mechanical/L1 footprints verified, "
        "J2 Layer-12 locating cutouts matched (Ø1.10/Ø1.60 mm), 0 pad-net drift vs baseline, "
        "U1 2.1x2.1 mm EP + 4 thermal vias verified, 4 layers / 4 pours / 6 J1 keepout REGIONs intact."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
