#!/usr/bin/env python3
"""Lock project DFM geometry in PCIe_to_M2.epcb2."""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eprj3_parser import (
    LAYER_BOTTOM,
    LAYER_IN1,
    LAYER_TOP,
    MIL_TO_MM,
    parse_log_documents,
    pcb_components,
    pcb_pad_nets,
)

BOARD = Path("PCIe_to_M2/pcb/PCIe_to_M2.epcb2")
HIGH_SPEED_NETS = {
    "PER0_P", "PER0_N", "PER1_P", "PER1_N", "PER2_P", "PER2_N",
    "PER3_P", "PER3_N", "PET0_P", "PET0_N", "PET1_P", "PET1_N",
    "PET2_P", "PET2_N", "PET3_P", "PET3_N", "REFCLK_P", "REFCLK_N",
}
MIN_ESCAPE_WIDTH_MM = 0.105
CONTROLLED_WIDTH_MM = 0.1575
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


def main() -> int:
    board_path = Path(sys.argv[1]) if len(sys.argv) > 1 else BOARD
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
            a = (b["startX"] * MIL_TO_MM, -b["startY"] * MIL_TO_MM)
            z = (b["endX"] * MIL_TO_MM, -b["endY"] * MIL_TO_MM)
            dx, dy = z[0] - a[0], z[1] - a[1]
            l2 = dx * dx + dy * dy
            t = max(0.0, min(1.0, ((hole[0] - a[0]) * dx + (hole[1] - a[1]) * dy) / l2)) if l2 else 0.0
            gaps.append(math.dist(hole, (a[0] + t * dx, a[1] + t * dy)) - 0.8 - (b["width"] * MIL_TO_MM) / 2.0)
    if not gaps or min(gaps) < 0.23 - 0.001:
        findings.append("H7 drill to In1.Cu +3V3 clearance below 0.23 mm or trunk missing")

    # 2. J2 +3V3 bridge/fanout overlap
    def seg_ends(b):
        return frozenset((
            (round(b["startX"] * MIL_TO_MM, 4), round(-b["startY"] * MIL_TO_MM, 4)),
            (round(b["endX"] * MIL_TO_MM, 4), round(-b["endY"] * MIL_TO_MM, 4)),
        ))

    bridge = [b for _, b in all_lines if b.get("layerId") == LAYER_TOP and b.get("netName") == "+3V3" and seg_ends(b) == frozenset(((25.3, 22.9), (31.5, 22.9))) and abs(b["width"] * MIL_TO_MM - 0.6) <= 0.005]
    fanout = [b for _, b in all_lines if b.get("layerId") == LAYER_TOP and b.get("netName") == "+3V3" and seg_ends(b) == frozenset(((29.1249, 22.5), (31.5, 22.5))) and abs(b["width"] * MIL_TO_MM - 0.3) <= 0.005]
    if len(bridge) != 1 or len(fanout) != 1:
        findings.append("J2 +3V3 bridge/fanout overlap geometry missing")

    # 3. High-speed width & sharp vertices
    hs_lines = [b for _, b in all_lines if b.get("netName") in HIGH_SPEED_NETS and b.get("layerId") in (LAYER_TOP, LAYER_BOTTOM)]
    too_narrow = [b for b in hs_lines if b["width"] * MIL_TO_MM < MIN_ESCAPE_WIDTH_MM - 0.0005]
    if too_narrow:
        findings.append(f"{len(too_narrow)} high-speed segments below {MIN_ESCAPE_WIDTH_MM:.3f} mm")
    controlled = [b for b in hs_lines if math.isclose(b["width"] * MIL_TO_MM, CONTROLLED_WIDTH_MM, abs_tol=0.001)]
    if not controlled:
        findings.append(f"No {CONTROLLED_WIDTH_MM:.4f} mm controlled-impedance segments remain")
    for b in hs_lines:
        for ep in seg_ends(b):
            for net, layer, vertex in PROHIBITED_SHARP_VERTICES:
                if b.get("netName") == net and b.get("layerId") == layer and math.dist(ep, vertex) <= 0.002:
                    findings.append(f"Pre-round5 acute vertex remains: {(net, vertex)}")

    # 4. J2 SMD pad count & anchors
    if "J2" not in comps:
        findings.append("J2 is missing")
    else:
        j2 = comps["J2"]
        j2_fp = fps[j2["attrs"]["Footprint"]]
        j2_pads = [b for _, b in j2_fp.iter_type("PAD")]
        if len(j2_pads) < 67:
            findings.append(f"J2 pad count {len(j2_pads)} < 67")
        for num in ("3", "73"):
            if pad_nets.get((j2["id"], num)) != "GND":
                findings.append(f"J2 logical GND anchor {num} net != GND")

    # 5. Via patterns & U1 thermal vias
    all_via_xy = {
        (round(b.get("centerX", b.get("x", 0.0)) * MIL_TO_MM, 4), round(-b.get("centerY", b.get("y", 0.0)) * MIL_TO_MM, 4))
        for _, b in all_vias
    }
    prohibited_vias = {(2.4, 4.0), (5.9, 17.3), (23.0, 24.0), (4.4, 15.4), (11.0, 13.765), (11.3, 13.765), (23.6, 24.0)}
    required_vias = {(2.2, 4.0), (6.15, 17.15), (24.2, 24.0), (3.93, 15.035), (11.5, 13.765)}
    if all_via_xy & prohibited_vias:
        findings.append(f"Pad-overlapping vias remain at {sorted(all_via_xy & prohibited_vias)}")
    if not required_vias <= all_via_xy:
        findings.append(f"Moved via pattern incomplete: {sorted(required_vias - all_via_xy)}")

    gnd_via_xy = {
        (round(b.get("centerX", b.get("x", 0.0)) * MIL_TO_MM, 3), round(-b.get("centerY", b.get("y", 0.0)) * MIL_TO_MM, 3))
        for _, b in all_vias if b.get("netName") == "GND"
    }
    if not U1_EXTERNAL_THERMAL_VIAS <= gnd_via_xy:
        findings.append("U1 external thermal-via pattern differs from DFM-reviewed pattern")

    print("# JLC DFM Constraint Audit\n")
    print(f"Board: `{board_path}`\n")
    if findings:
        print(f"Result: **FAIL** ({len(findings)} findings)")
        for f in findings:
            print(f"- {f}")
        return 1
    print(
        f"Result: **PASS**. Controlled-impedance {CONTROLLED_WIDTH_MM:.4f} mm runs, "
        "H7 clearance, J2 +3V3 bridge, via relocations, and U1 thermal vias verified."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
