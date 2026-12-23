#!/usr/bin/env python3
"""Lock the reviewed RT8296A footprint and its DFM-safe thermal implementation in .epcb2."""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eprj3_parser import LAYER_TOP, MIL_TO_MM, parse_log_documents, pcb_components, pcb_pad_nets

BOARD = Path("PCIe_to_M2_readonly_baseline/pcb/PCIe_to_M2.epcb2")
ORIGIN_FP = "Production:RT8296AHZSP_SOP8_EP_Option1_JLC_C259730"
THERMAL_VIA_POSITIONS = {
    (7.3, 12.6),
    (8.1, 12.6),
    (7.3, 16.2),
    (8.1, 16.2),
}


def main() -> int:
    board_path = Path(sys.argv[1]) if len(sys.argv) > 1 else BOARD
    docs = parse_log_documents(board_path.resolve())
    pcb = next(d for d in docs if d.doc_type == "PCB")
    fps = {d.uuid: d for d in docs if d.doc_type == "FOOTPRINT"}
    comps = pcb_components(pcb)
    pad_nets = pcb_pad_nets(pcb)
    findings: list[str] = []

    if "U1" not in comps:
        raise SystemExit("U1 is missing")
    u1 = comps["U1"]
    u1_fp = fps[u1["attrs"]["Footprint"]]
    u1_fp_title = u1_fp.records.get(("META", "META"), (0, {}))[1].get("title", "")
    if u1_fp_title != ORIGIN_FP:
        findings.append(f"U1 footprint is {u1_fp_title}, expected {ORIGIN_FP}")

    pads = {str(b.get("num")): b for _, b in u1_fp.iter_type("PAD") if b.get("num")}
    if "9" not in pads:
        findings.append("U1 exposed pad 9 is missing")
    else:
        ep = pads["9"]
        if pad_nets.get((u1["id"], "9")) != "GND":
            findings.append(f"U1.9 net is {pad_nets.get((u1['id'], '9'))}, expected GND")
        dp = ep.get("defaultPad", {})
        w = float(dp["width"]) * MIL_TO_MM
        h = float(dp["height"]) * MIL_TO_MM
        if not (math.isclose(w, 2.4, abs_tol=0.001) and math.isclose(h, 2.4, abs_tol=0.001)):
            findings.append(f"U1.9 land is {w:.3f} x {h:.3f} mm, expected 2.4 x 2.4 mm")

        ux, uy = float(u1["comp"]["x"]) * MIL_TO_MM, -float(u1["comp"]["y"]) * MIL_TO_MM
        rot_rad = math.radians(float(u1["comp"].get("angle") or 0.0))
        dx_local = float(ep["centerX"]) * MIL_TO_MM
        dy_local = -float(ep["centerY"]) * MIL_TO_MM
        ep_cx = ux + dx_local * math.cos(rot_rad) - dy_local * math.sin(rot_rad)
        ep_cy = uy + dx_local * math.sin(rot_rad) + dy_local * math.cos(rot_rad)
        half_x = (abs(w * math.cos(rot_rad)) + abs(h * math.sin(rot_rad))) / 2.0
        half_y = (abs(w * math.sin(rot_rad)) + abs(h * math.cos(rot_rad))) / 2.0
        x0, x1 = ep_cx - half_x, ep_cx + half_x
        y0, y1 = ep_cy - half_y, ep_cy + half_y

        vias_in_pad = 0
        actual_thermal = set()
        for _, v in pcb.iter_type("VIA"):
            if v.get("netName") != "GND":
                continue
            vx = float(v["centerX"]) * MIL_TO_MM
            vy = -float(v["centerY"]) * MIL_TO_MM
            if x0 <= vx <= x1 and y0 <= vy <= y1:
                vias_in_pad += 1
            loc = (round(vx, 3), round(vy, 3))
            if loc in THERMAL_VIA_POSITIONS:
                actual_thermal.add(loc)
                drill = float(v["holeDiameter"]) * MIL_TO_MM
                if not math.isclose(drill, 0.3, abs_tol=0.001):
                    findings.append(f"U1 thermal via at {loc} drill is {drill:.3f} mm")

        if vias_in_pad:
            findings.append(f"U1.9 contains {vias_in_pad} GND vias; unfilled via-in-pad is prohibited")
        if actual_thermal != THERMAL_VIA_POSITIONS:
            findings.append(f"U1 thermal vias {sorted(actual_thermal)} != {sorted(THERMAL_VIA_POSITIONS)}")

        expected_necks = {
            tuple(sorted(((7.3, 12.6), (7.3, 13.2)))),
            tuple(sorted(((8.1, 12.6), (8.1, 13.2)))),
            tuple(sorted(((7.3, 15.6), (7.3, 16.2)))),
            tuple(sorted(((8.1, 15.6), (8.1, 16.2)))),
        }
        actual_necks = set()
        for _, ln in pcb.iter_type("LINE"):
            if ln.get("layerId") != LAYER_TOP or ln.get("netName") != "GND":
                continue
            s = (round(ln["startX"] * MIL_TO_MM, 3), round(-ln["startY"] * MIL_TO_MM, 3))
            e = (round(ln["endX"] * MIL_TO_MM, 3), round(-ln["endY"] * MIL_TO_MM, 3))
            norm = tuple(sorted((s, e)))
            if norm in expected_necks:
                actual_necks.add(norm)
                if ln["width"] * MIL_TO_MM < 0.399:
                    findings.append(f"U1 thermal neck at {norm} narrower than 0.40 mm")
        if actual_necks != expected_necks:
            findings.append("U1 is missing one or more 0.40 mm thermal necks")

    print("# RT8296A Footprint / Thermal Audit\n")
    print(f"Board: `{board_path}`\n")
    if findings:
        print(f"Result: **FAIL** ({len(findings)} findings)")
        for f in findings:
            print(f"- {f}")
        return 1
    print(
        "Result: **PASS**. U1 uses RT8296AHZSP/C259730 SOP-8-EP Option-1, pad 9 is "
        "2.4 x 2.4 mm GND with 0 via-in-pad, and 4 external 0.30 mm GND thermal vias "
        "connect through 0.40 mm copper necks."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
