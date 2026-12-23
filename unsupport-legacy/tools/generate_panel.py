#!/usr/bin/env python3
"""Deterministic Route A top-edge process-strip panel generator for EasyEDA Pro (.eprj3).

Generates `fabrication/panel_top_edge/PCIe_to_M2_panel.eprj3` (gitignored) from
`PCIe_to_M2_readonly_baseline/` without modifying the single-board SSoT or refilling inner GND zones.

Geometry (EasyEDA Pro coordinates: X in [0, 99.300] mm, Y up, J1 at Y=-38.000 mm,
board top at Y=+0.250 mm, process strip Y in (+0.250, +32.250] mm):
  - Panel outer dimensions: 99.300 x 70.250 mm
  - Saw line (finished height 38.500 mm): Y = +0.500 mm
  - 4x 2.0 mm routing slots at Y in [+0.500, +2.500] mm leaving 3x 6.0 mm tabs:
      [12.0, 18.0], [46.65, 52.65], [81.3, 87.3] mm
  - 15x Ø0.50 mm NPTH mousebites at Y = +0.600 mm (5 per tab, 1.0 mm pitch)
  - 4x Ø2.00 mm NPTH tooling holes (TOOL1-4): (5, 27), (94.3, 27), (5, 5), (94.3, 5) mm
  - 3x Ø1.00 mm / Ø2.00 mm mask fiducials (FID1-3): (12, 27), (87.3, 27), (12, 5) mm
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eprj3_parser import (
    LAYER_BOARD_OUTLINE,
    LAYER_TOP,
    LAYER_TOP_ASSY,
    MIL_TO_MM,
    MM_TO_MIL,
    arc_bbox_mm,
    get_main_doc,
    parse_log_documents,
    path_points_mm,
    pcb_components,
)

ROOT = Path(__file__).resolve().parents[1]
SRC_PROJ = ROOT / "PCIe_to_M2_readonly_baseline"
OUT_DIR = ROOT / "fabrication" / "panel_top_edge"

PANEL_TOP_MM = 32.250
SAW_Y_MM = 0.500
SLOT_Y0_MM = 0.500
SLOT_Y1_MM = 2.500
SLOTS_X_MM = [(2.0, 12.0), (18.0, 46.65), (52.65, 81.3), (87.3, 97.3)]
TABS_X_CENTER_MM = [15.0, 49.65, 84.3]
MOUSEBITE_Y_MM = 0.600
TOOL_HOLES_MM = [(5.0, 27.0), (94.3, 27.0), (5.0, 5.0), (94.3, 5.0)]
FIDUCIALS_MM = [(12.0, 27.0), (87.3, 27.0), (12.0, 5.0)]


def mm(val: float) -> float:
    return round(val * MM_TO_MIL, 5)


def rec(h: dict, b: dict) -> str:
    return (
        f"{json.dumps(h, separators=(',', ':'), ensure_ascii=False)}||"
        f"{json.dumps(b, separators=(',', ':'), ensure_ascii=False)}|"
    )


def verify_panel_copper_clean(pcb_path: Path) -> None:
    """Fail closed if any non-fiducial copper/via/pad/pour/fill/arc exists in Y > +0.250 mm."""
    doc = get_main_doc(pcb_path, "PCB")
    fid_set = {(round(x, 2), round(y, 2)) for x, y in FIDUCIALS_MM}
    for _, b in doc.iter_type("LINE"):
        if b.get("layerId") in (1, 2, 15, 16):
            if b["startY"] * MIL_TO_MM > 0.251 or b["endY"] * MIL_TO_MM > 0.251:
                raise RuntimeError(f"Copper LINE in process strip: {b}")
    for _, b in doc.iter_type("ARC"):
        if b.get("layerId") in (1, 2, 15, 16):
            _, _, _, ay1 = arc_bbox_mm(b)
            if ay1 > 0.251:
                raise RuntimeError(f"Copper ARC in process strip: {b}")
    for rtype in ("FILL", "POLY", "POUR"):
        for _, b in doc.iter_type(rtype):
            if b.get("layerId") in (1, 2, 15, 16):
                for _, py in path_points_mm(b.get("path", [])):
                    if py > 0.251:
                        raise RuntimeError(f"Copper {rtype} in process strip at Y={py:.3f} mm")
    # @invariant: EasyEDA Pro POURED.pourFill uses 10-mil internal units (10 * MIL_TO_MM = 0.254 mm)
    # and references its owning POUR via id=["POURED", pour_id] for layerId resolution.
    pour_layers = {pid: b.get("layerId") for pid, b in doc.iter_type("POUR")}
    for rid, b in doc.iter_type("POURED"):
        try:
            pid = json.loads(rid)[1]
        except Exception:
            pid = ""
        if pour_layers.get(pid) in (1, 2, 15, 16):
            for fill in b.get("pourFill", []):
                for _, py in path_points_mm(fill.get("path", [])):
                    if py * 10.0 > 0.251:
                        raise RuntimeError(f"Copper POURED ({pid}) in process strip at Y={py * 10.0:.3f} mm")
    for _, b in doc.iter_type("VIA"):
        cy = b.get("centerY", b.get("y", 0)) * MIL_TO_MM
        if cy > 0.251:
            raise RuntimeError(f"VIA in process strip at Y={cy:.3f} mm")
    for _, b in doc.iter_type("PAD"):
        cx = b.get("centerX", 0) * MIL_TO_MM
        cy = b.get("centerY", 0) * MIL_TO_MM
        if cy > 0.251 and b.get("plated", True):
            if (round(cx, 2), round(cy, 2)) not in fid_set:
                raise RuntimeError(f"Unexpected plated PAD in process strip at ({cx:.2f}, {cy:.2f})")
    all_docs = parse_log_documents(pcb_path)
    fps = {d.uuid: d for d in all_docs if d.doc_type == "FOOTPRINT"}
    for des, comp in pcb_components(doc).items():
        fp = fps.get(comp["attrs"].get("Footprint", ""))
        if not fp:
            continue
        cx_m = float(comp["comp"]["x"]) * MIL_TO_MM
        cy_m = float(comp["comp"]["y"]) * MIL_TO_MM
        for _, p in fp.iter_type("PAD"):
            py = cy_m + float(p.get("centerY", 0)) * MIL_TO_MM
            if py > 0.251 and p.get("plated", True):
                raise RuntimeError(f"Unexpected footprint {des} plated PAD in process strip at Y={py:.2f}")


def build_panel() -> Path:
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    shutil.copytree(SRC_PROJ, OUT_DIR)

    # Rename .eprj3 index file
    src_eprj = OUT_DIR / "PCIe_to_M2.eprj3"
    dst_eprj = OUT_DIR / "PCIe_to_M2_panel.eprj3"
    eprj_data = json.loads(src_eprj.read_text(encoding="utf-8"))
    eprj_data["name"] = "PCIe_to_M2_panel"
    eprj_data["profile"]["owner"] = {"uuid": "", "username": "", "nickname": ""}
    dst_eprj.write_text(json.dumps(eprj_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    src_eprj.unlink()

    pcb_path = OUT_DIR / "pcb" / "PCIe_to_M2.epcb2"
    lines = pcb_path.read_text(encoding="utf-8").splitlines()
    out_lines: list[str] = []
    in_pcb = False
    replaced_outline = False

    for line in lines:
        if not line.strip() or "||" not in line:
            out_lines.append(line)
            continue
        h_s, b_s = line.split("||", 1)
        h = json.loads(h_s)
        b_raw = b_s.rstrip("|").strip()
        b = json.loads(b_raw) if b_raw else None
        if not isinstance(b, dict):
            out_lines.append(line)
            continue
        if h["type"] == "DOCHEAD":
            in_pcb = b.get("docType") == "PCB"
        elif in_pcb and h["type"] == "POLY" and b.get("layerId") == LAYER_BOARD_OUTLINE:
            path = b.get("path", [])
            # Replace top horizontal edge (0, +0.250 mm) -> (99.300, +0.250 mm) with Y=+32.250 mm
            new_path = list(path)
            for i in range(len(new_path) - 3):
                if (
                    isinstance(new_path[i], (int, float))
                    and abs(new_path[i] - 0) < 0.01
                    and abs(new_path[i + 1] * MIL_TO_MM - 0.250) < 0.01
                    and abs(new_path[i + 2] * MIL_TO_MM - 99.300) < 0.01
                    and abs(new_path[i + 3] * MIL_TO_MM - 0.250) < 0.01
                ):
                    new_path[i + 1] = mm(PANEL_TOP_MM)
                    new_path[i + 3] = mm(PANEL_TOP_MM)
                    replaced_outline = True
            if not replaced_outline:
                raise RuntimeError("Failed to locate top horizontal edge at Y=+0.250 mm in BOARD_OUTLINE")
            b["path"] = new_path
            line = rec(h, b)
        out_lines.append(line)

    # Append panel features to the end of the PCB document
    extra: list[str] = []
    max_ticket = max(
        (int(json.loads(line.split("||", 1)[0]).get("ticket", 0)) for line in out_lines if "||" in line),
        default=0,
    )
    t = max_ticket + 1000

    # Saw line & board-top reference on Top Assembly layer
    for idx, y_ref in enumerate((0.250, SAW_Y_MM)):
        t += 1
        extra.append(
            rec(
                {"type": "LINE", "ticket": t, "id": f"pnl_ref_{idx}"},
                {
                    "layerId": LAYER_TOP_ASSY,
                    "groupId": "",
                    "locked": False,
                    "zIndex": t,
                    "partitionId": None,
                    "netName": "",
                    "startX": mm(0.0),
                    "startY": mm(y_ref),
                    "endX": mm(99.300),
                    "endY": mm(y_ref),
                    "width": mm(0.15),
                },
            )
        )

    # 4x routing slots on BOARD_OUTLINE
    for idx, (x0, x1) in enumerate(SLOTS_X_MM):
        t += 1
        extra.append(
            rec(
                {"type": "POLY", "ticket": t, "id": f"pnl_slot_{idx}"},
                {
                    "layerId": LAYER_BOARD_OUTLINE,
                    "groupId": "",
                    "locked": False,
                    "zIndex": t,
                    "partitionId": None,
                    "polyType": "BOARD_OUTLINE",
                    "netName": "",
                    "width": mm(0.15),
                    "path": [
                        mm(x0), mm(SLOT_Y0_MM),
                        "L",
                        mm(x1), mm(SLOT_Y0_MM),
                        mm(x1), mm(SLOT_Y1_MM),
                        mm(x0), mm(SLOT_Y1_MM),
                        mm(x0), mm(SLOT_Y0_MM),
                    ],
                },
            )
        )

    def npth_pad(pid: str, cx_mm: float, cy_mm: float, dia_mm: float) -> str:
        nonlocal t
        t += 1
        return rec(
            {"type": "PAD", "ticket": t, "id": pid},
            {
                "layerId": 12,
                "groupId": "",
                "locked": False,
                "zIndex": t,
                "partitionId": None,
                "netName": "",
                "num": "",
                "centerX": mm(cx_mm),
                "centerY": mm(cy_mm),
                "padAngle": 0,
                "hole": {"holeType": "ROUND", "width": mm(dia_mm), "height": mm(dia_mm)},
                "defaultPad": {"padType": "ELLIPSE", "width": mm(dia_mm), "height": mm(dia_mm), "radius": 0},
                "specialPad": [],
                "padOffsetX": 0,
                "padOffsetY": 0,
                "relativeAngle": 0,
                "plated": False,
                "padType": "NORMAL",
                "topSolderExpansion": None,
                "bottomSolderExpansion": None,
                "topPasteExpansion": -1000,
                "bottomPasteExpansion": -1000,
                "connectMode": None,
                "spokeSpace": None,
                "spokeWidth": None,
                "spokeAngle": None,
                "unusedInnerLayers": [],
                "refs": [],
                "padLen": None,
            },
        )

    # 15x Ø0.50 mm NPTH mousebites
    mb_idx = 0
    for cx_tab in TABS_X_CENTER_MM:
        for dx in (-2.0, -1.0, 0.0, 1.0, 2.0):
            mb_idx += 1
            extra.append(npth_pad(f"pnl_mb_{mb_idx}", cx_tab + dx, MOUSEBITE_Y_MM, 0.50))

    # 4x Ø2.00 mm NPTH tooling holes
    for idx, (tx, ty) in enumerate(TOOL_HOLES_MM, start=1):
        extra.append(npth_pad(f"pnl_tool_{idx}", tx, ty, 2.00))

    # 3x optical fiducials (Ø1.00 mm Top copper, Ø2.00 mm mask opening, no paste)
    for idx, (fx, fy) in enumerate(FIDUCIALS_MM, start=1):
        t += 1
        extra.append(
            rec(
                {"type": "PAD", "ticket": t, "id": f"pnl_fid_{idx}"},
                {
                    "layerId": LAYER_TOP,
                    "groupId": "",
                    "locked": False,
                    "zIndex": t,
                    "partitionId": None,
                    "netName": "",
                    "num": "",
                    "centerX": mm(fx),
                    "centerY": mm(fy),
                    "padAngle": 0,
                    "hole": {"holeType": "ROUND", "width": 0, "height": 0},
                    "defaultPad": {"padType": "ELLIPSE", "width": mm(1.00), "height": mm(1.00), "radius": 0},
                    "specialPad": [],
                    "padOffsetX": 0,
                    "padOffsetY": 0,
                    "relativeAngle": 0,
                    "plated": True,
                    "padType": "NORMAL",
                    "topSolderExpansion": mm(0.50),
                    "bottomSolderExpansion": None,
                    "topPasteExpansion": -1000,
                    "bottomPasteExpansion": None,
                    "connectMode": None,
                    "spokeSpace": None,
                    "spokeWidth": None,
                    "spokeAngle": None,
                    "unusedInnerLayers": [],
                    "refs": [],
                    "padLen": None,
                },
            )
        )

    pcb_path.write_text("\n".join(out_lines + extra) + "\n", encoding="utf-8")

    # Verify panel outline & strip cleanliness
    panel_doc = get_main_doc(pcb_path, "PCB")
    ox, oy = [], []
    for _, b in panel_doc.iter_type("POLY"):
        if b.get("layerId") == LAYER_BOARD_OUTLINE:
            for x, y in path_points_mm(b.get("path", [])):
                ox.append(x)
                oy.append(y)
    w = max(ox) - min(ox)
    h = max(oy) - min(oy)
    if abs(w - 99.300) > 0.01 or abs(h - 70.250) > 0.01:
        raise RuntimeError(f"Panel dimensions mismatch: {w:.3f} x {h:.3f} mm")
    verify_panel_copper_clean(pcb_path)
    print(f"Route A panel built: {dst_eprj} ({w:.3f} x {h:.3f} mm, copper-clean strip PASS)")
    return dst_eprj


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.parse_args()
    build_panel()
