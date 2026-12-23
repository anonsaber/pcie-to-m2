#!/usr/bin/env python3
"""Lock C601195 orientation and the native 2260 mounting axis in .epcb2."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eprj3_parser import LAYER_TOP, MIL_TO_MM, parse_log_documents, pcb_components

BOARD = Path("PCIe_to_M2_native/pcb/PCB1.epcb2")
LEGACY_BOARD = Path("unsupport-legacy/PCIe_to_M2_readonly_baseline/pcb/PCIe_to_M2.epcb2")
J2_ORIGIN_FP = "Production:UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195"
J2_NATIVE_FP = "CONN-SMD_91302-32-067RDM"
LOCATING_HOLES = {
    "H6": ("Custom:J2_Locating_Hole_1p10mm", (26.85, 24.0), 1.10),
    "H7": ("Custom:J2_Locating_Hole_1p60mm", (26.85, 4.0), 1.60),
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("board", nargs="?", type=Path, default=None, help="Path to .epcb2 board file (default: native PCB1.epcb2)")
    ap.add_argument("--legacy", action="store_true", help="Audit unmaintained legacy baseline (unsupport-legacy/)")
    ap.add_argument(
        "--allow-j2-builtin-locating-slots",
        action="store_true",
        help="Explicitly authorize official J2 footprint with built-in Layer-12 locating cutouts (H6/H7 absent)",
    )
    parsed = ap.parse_args(argv)
    builtin_slots = parsed.allow_j2_builtin_locating_slots
    board_path = parsed.board if parsed.board is not None else (LEGACY_BOARD if parsed.legacy else BOARD)
    docs = parse_log_documents(board_path.resolve())
    pcb = next(d for d in docs if d.doc_type == "PCB")
    fps = {d.uuid: d for d in docs if d.doc_type == "FOOTPRINT"}
    comps = pcb_components(pcb)
    findings: list[str] = []

    if "J2" not in comps or "H3" not in comps:
        raise SystemExit("J2 or H3 is missing")

    j2, h3 = comps["J2"], comps["H3"]
    j2_fp = fps[j2["attrs"]["Footprint"]]
    j2_fp_title = j2_fp.records.get(("META", "META"), (0, {}))[1].get("title", "")
    expected_fp = J2_NATIVE_FP if builtin_slots else J2_ORIGIN_FP
    if j2_fp_title != expected_fp:
        hint = (
            " (pass --allow-j2-builtin-locating-slots to explicitly authorize official J2 built-in slots)"
            if j2_fp_title == J2_NATIVE_FP and not builtin_slots
            else ""
        )
        findings.append(f"J2 footprint is {j2_fp_title} (expected {expected_fp}){hint}")
    if j2["comp"].get("layerId") != LAYER_TOP:
        findings.append("J2 is not on Top layer")
    j2_rot = float(j2["comp"].get("angle") or 0.0)
    if not math.isclose(j2_rot, 90.0, abs_tol=0.001):
        findings.append(f"J2 rotation is {j2_rot:.3f} deg, expected 90 deg")

    j2_pads = [b for _, b in j2_fp.iter_type("PAD")]
    unnumbered = [p for p in j2_pads if not p.get("num")]
    if unnumbered:
        findings.append(f"J2 contains {len(unnumbered)} unnumbered pads")

    if builtin_slots:
        for ref in LOCATING_HOLES:
            if ref in comps:
                findings.append(f"{ref} standalone locating hole must be absent when using J2 built-in locating slots")
    else:
        for ref, (exp_fp, exp_pos, exp_drill) in LOCATING_HOLES.items():
            if ref not in comps:
                findings.append(
                    f"{ref} locating hole is missing (pass --allow-j2-builtin-locating-slots "
                    "if using official J2 built-in Layer-12 locating cutouts)"
                )
                continue
            hole = comps[ref]
            h_fp = fps[hole["attrs"]["Footprint"]]
            h_fp_title = h_fp.records.get(("META", "META"), (0, {}))[1].get("title", "")
            if h_fp_title != exp_fp:
                findings.append(f"{ref} footprint is {h_fp_title}")
            hx = hole["comp"]["x"] * MIL_TO_MM
            hy = -hole["comp"]["y"] * MIL_TO_MM
            if not (math.isclose(hx, exp_pos[0], abs_tol=0.01) and math.isclose(hy, exp_pos[1], abs_tol=0.01)):
                findings.append(f"{ref} position changed: ({hx:.3f}, {hy:.3f}) mm")
            hpads = [b for _, b in h_fp.iter_type("PAD")]
            if len(hpads) != 1:
                findings.append(f"{ref} must contain exactly one NPTH pad")
                continue
            p = hpads[0]
            drill = p.get("hole", {}).get("width", 0.0) * MIL_TO_MM
            if p.get("plated", True) or not math.isclose(drill, exp_drill, abs_tol=0.01):
                findings.append(f"{ref} is not expected {exp_drill:.2f} mm NPTH (plated={p.get('plated')}, drill={drill:.3f})")

    # Check pin 1 vs pin 75 orientation (J2 rotated +90 deg CCW: local (x, y) -> KiCad (x_0 + y, y_0 - x))
    pad_map = {str(p.get("num")): p for p in j2_pads if p.get("num")}
    if "1" not in pad_map or "75" not in pad_map:
        findings.append("J2 pin 1 or pin 75 is missing")
    else:
        jx, jy = j2["comp"]["x"] * MIL_TO_MM, -j2["comp"]["y"] * MIL_TO_MM
        def world_kicad(p):
            lx, ly = p["centerX"] * MIL_TO_MM, -p["centerY"] * MIL_TO_MM
            rad = math.radians(j2_rot)
            # EasyEDA CCW angle -> KiCad Y-down: dx = lx*cos + ly*sin, dy = -lx*sin + ly*cos
            return jx + lx * math.cos(rad) + ly * math.sin(rad), jy - lx * math.sin(rad) + ly * math.cos(rad)
        p1, p75 = world_kicad(pad_map["1"]), world_kicad(pad_map["75"])
        if not (p1[1] > p75[1] and math.isclose(p1[0], p75[0], abs_tol=0.05)):
            findings.append(f"J2 pin-1 end orientation unexpected: pin1={p1}, pin75={p75}")

    j2_pos = (j2["comp"]["x"] * MIL_TO_MM, -j2["comp"]["y"] * MIL_TO_MM)
    h3_pos = (h3["comp"]["x"] * MIL_TO_MM, -h3["comp"]["y"] * MIL_TO_MM)
    axis = (h3_pos[0] - j2_pos[0], h3_pos[1] - j2_pos[1])
    if not (math.isclose(axis[0], 59.75, abs_tol=0.05) and math.isclose(axis[1], 0.0, abs_tol=0.05)):
        findings.append(f"J2-to-H3 insertion axis changed: delta={axis} mm")

    print("# J2 C601195 Orientation Audit\n")
    if findings:
        print(f"Result: **FAIL** ({len(findings)} findings)")
        for f in findings:
            print(f"- {f}")
        return 1
    active = ["--allow-j2-builtin-locating-slots"] if builtin_slots else []
    print(f"Active design exceptions: {active or 'none'}")
    print(
        f"Result: **PASS**. J2 (rot={j2_rot:.1f} deg), {'official J2 built-in locating slots (H6/H7 absent)' if builtin_slots else 'locating holes H6/H7'}, "
        f"and J2->H3 2260 axis ({axis[0]:.2f}, {axis[1]:.2f} mm) verified."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
