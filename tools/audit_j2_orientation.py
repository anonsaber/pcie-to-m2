#!/usr/bin/env python3
"""Lock C601195 orientation and the native 2260 mounting axis."""

from pathlib import Path
import math
import os
import sys

KICAD_ROOT = Path("/Applications/KiCad/KiCad.app/Contents")
KICAD_PYTHON = KICAD_ROOT / "Frameworks/Python.framework/Versions/3.9/bin/python3.9"
KICAD_SITE = KICAD_ROOT / "Frameworks/Python.framework/Versions/3.9/lib/python3.9/site-packages"
if os.environ.get("PCIE_M2_KICAD_PYTHON") != "1":
    if not KICAD_PYTHON.exists():
        raise SystemExit(
            "KiCad Python not found. Run this audit on a machine with KiCad installed: "
            f"{KICAD_PYTHON}"
        )
    env = dict(os.environ, PCIE_M2_KICAD_PYTHON="1")
    os.execve(str(KICAD_PYTHON), [str(KICAD_PYTHON), *sys.argv], env)
sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402


BOARD = Path("PCIe_to_M2.kicad_pcb")
J2_FOOTPRINT = "Production:UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195"
LOCATING_HOLES = {
    "H6": ("Custom:J2_Locating_Hole_1p10mm", (26.85, 24.0), 1.10),
    "H7": ("Custom:J2_Locating_Hole_1p60mm", (26.85, 4.0), 1.60),
}


def point_mm(item):
    point = item.GetPosition()
    return pcbnew.ToMM(point.x), pcbnew.ToMM(point.y)


def main():
    board_path = Path(sys.argv[1]) if len(sys.argv) > 1 else BOARD
    board = pcbnew.LoadBoard(str(board_path.resolve()))
    findings = []
    j2 = board.FindFootprintByReference("J2")
    h3 = board.FindFootprintByReference("H3")
    if j2 is None or h3 is None:
        raise SystemExit("J2 or H3 is missing")

    if j2.GetFPIDAsString() != J2_FOOTPRINT:
        findings.append(f"J2 footprint is {j2.GetFPIDAsString()}")
    if j2.GetLayer() != pcbnew.F_Cu:
        findings.append("J2 is not on the front/component side")
    if not math.isclose(j2.GetOrientationDegrees(), 90.0, abs_tol=0.001):
        findings.append(f"J2 rotation is {j2.GetOrientationDegrees():.3f} deg, expected 90 deg")

    unnumbered_j2_pads = [pad for pad in j2.Pads() if not pad.GetNumber()]
    if unnumbered_j2_pads:
        findings.append(f"J2 still contains {len(unnumbered_j2_pads)} unnumbered pads")

    for reference, (footprint_id, expected_position, expected_drill) in LOCATING_HOLES.items():
        hole = board.FindFootprintByReference(reference)
        if hole is None:
            findings.append(f"{reference} locating hole is missing")
            continue
        if hole.GetFPIDAsString() != footprint_id:
            findings.append(f"{reference} footprint is {hole.GetFPIDAsString()}")
        position = point_mm(hole)
        if not all(math.isclose(actual, expected, abs_tol=0.001) for actual, expected in zip(position, expected_position)):
            findings.append(f"{reference} position changed: {position} mm")
        pads = list(hole.Pads())
        if len(pads) != 1:
            findings.append(f"{reference} must contain exactly one NPTH pad")
            continue
        pad = pads[0]
        drill = pcbnew.ToMM(pad.GetDrillSize().x)
        if pad.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH or not math.isclose(drill, expected_drill, abs_tol=0.001):
            findings.append(f"{reference} is not the expected {expected_drill:.2f} mm NPTH")

    pin1 = j2.FindPadByNumber("1")
    pin75 = j2.FindPadByNumber("75")
    if pin1 is None or pin75 is None:
        findings.append("J2 pin 1 or pin 75 is missing")
    else:
        p1 = point_mm(pin1)
        p75 = point_mm(pin75)
        if not (p1[1] > p75[1] and math.isclose(p1[0], p75[0], abs_tol=0.01)):
            findings.append(f"J2 pin-1 end is reversed: pin1={p1}, pin75={p75}")

    j2_pos = point_mm(j2)
    h3_pos = point_mm(h3)
    axis = (h3_pos[0] - j2_pos[0], h3_pos[1] - j2_pos[1])
    # 基准链（勿再改错）：本值是「J2 封装原点 -> H3」= 59.75 mm，不是连接器图上的 DIM.P。
    #   连接器定位柱线 x = 26.85（= 孔 H6/H7 中心）
    #   Foxconn 317-0000-2273 sheet3 TYPE/DIM.P 表：2260 -> DIM.P = 58.25（基准 = 定位柱线）
    #   J2 封装原点 x = 25.35（= 两排焊盘场中心），与定位柱线相差 26.85 - 25.35 = 1.50
    #   故 J2 原点 -> H3 = 58.25 + 1.50 = 59.75 mm
    # 历史坑：曾用 58.65（= 把 DIM.P 直接当成 J2 原点基准）把 H3 锁在 (84,14)，
    # 比正确值少 1.10 mm；本条断言会把该错误锁成 PASS，务必保持 59.75。
    if not (math.isclose(axis[0], 59.75, abs_tol=0.05) and math.isclose(axis[1], 0.0, abs_tol=0.05)):
        findings.append(f"J2-to-H3 insertion axis changed: delta={axis} mm")

    print("# J2 C601195 Orientation Audit\n")
    print(f"Board: `{board_path.name}`")
    if findings:
        print(f"Result: **FAIL** ({len(findings)} findings)\n")
        for finding in findings:
            print(f"- {finding}")
        raise SystemExit(1)
    print(
        "Result: **PASS**. J2 is front-side/90 deg, pin 1 remains at the reviewed end, "
        "the two connector locating holes remain locked as H6/H7, and the M.2 insertion axis points from J2 toward the native 2260 standoff. "
        "The 2280 target uses the documented external adapter; physical fit still requires first-article testing."
    )


if __name__ == "__main__":
    main()
