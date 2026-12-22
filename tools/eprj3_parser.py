#!/usr/bin/env python3
"""Shared parser for EasyEDA Pro (.eprj3 / .epcb2 / .esch2) log-document files.

Coordinate conventions (from `lceda-pro doc format`):
  - PCB (.epcb2, FOOTPRINT): units in mil (1 mil = 0.0254 mm), Y-axis UP.
    Note: KiCad-imported boards map KiCad (x_mm, y_mm) -> EasyEDA (x_mm / 0.0254, -y_mm / 0.0254).
  - Schematic (.esch2, SYMBOL): units in 10 mil (0.254 mm), Y-axis UP.
  - Layer IDs in PCB: 1=Top, 2=Bottom, 15=In1.Cu, 16=In2.Cu, 11=BoardOutline, 12=Multi/Document.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

MIL_TO_MM = 0.0254
MM_TO_MIL = 1.0 / MIL_TO_MM

LAYER_TOP = 1
LAYER_BOTTOM = 2
LAYER_TOP_SILK = 3
LAYER_BOT_SILK = 4
LAYER_TOP_MASK = 5
LAYER_BOT_MASK = 6
LAYER_TOP_PASTE = 7
LAYER_BOT_PASTE = 8
LAYER_TOP_ASSY = 9
LAYER_BOT_ASSY = 10
LAYER_BOARD_OUTLINE = 11
LAYER_MULTI = 12
LAYER_DOCUMENT = 13
LAYER_IN1 = 15
LAYER_IN2 = 16


@dataclass
class EdaDocument:
    """Single logical document inside an .epcb2 or .esch2 log file."""

    doc_type: str
    uuid: str
    head: dict[str, Any]
    records: dict[tuple[str, str], tuple[int, dict[str, Any]]] = field(default_factory=dict)

    def apply_record(self, header: dict[str, Any], body: Any) -> None:
        rtype = header.get("type", "")
        rid = str(header.get("id", ""))
        ticket = int(header.get("ticket", 0))
        key = (rtype, rid)
        prev = self.records.get(key)
        if prev is not None and prev[0] > ticket:
            return
        if body is None or body == "" or not isinstance(body, dict):
            self.records.pop(key, None)
            return
        self.records[key] = (ticket, body)

    def iter_type(self, rtype: str) -> list[tuple[str, dict[str, Any]]]:
        return [
            (rid, body)
            for (t, rid), (_, body) in self.records.items()
            if t == rtype
        ]


def parse_log_documents(path: Path) -> list[EdaDocument]:
    """Parse an .epcb2 or .esch2 file into eventually-consistent EdaDocument objects."""
    docs: list[EdaDocument] = []
    cur: EdaDocument | None = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or "||" not in line:
            continue
        h_str, b_str = line.split("||", 1)
        header = json.loads(h_str)
        b_clean = b_str.rstrip("|").strip()
        body = json.loads(b_clean) if b_clean else None
        if header.get("type") == "DOCHEAD" and isinstance(body, dict):
            cur = EdaDocument(
                doc_type=body.get("docType", ""),
                uuid=body.get("uuid", ""),
                head=body,
            )
            docs.append(cur)
        elif cur is not None:
            cur.apply_record(header, body)
    return docs


def get_main_doc(path: Path, doc_type: str) -> EdaDocument:
    """Return the primary document matching doc_type (e.g. 'PCB' or 'SCH_PAGE')."""
    docs = parse_log_documents(path)
    for doc in docs:
        if doc.doc_type == doc_type:
            return doc
    raise RuntimeError(f"Document type '{doc_type}' not found in {path}")


def _arc_points_mm(sx: float, sy: float, ex: float, ey: float, angle_deg: float) -> list[tuple[float, float]]:
    """Sample points (including cardinal extrema) along an arc from (sx, sy) to (ex, ey)."""
    pts = [(sx, sy), (ex, ey)]
    ang = float(angle_deg)
    if abs(ang) < 1e-6 or abs(ang) >= 360.0 - 1e-6:
        return pts
    dx, dy = ex - sx, ey - sy
    d = math.hypot(dx, dy)
    if d < 1e-9:
        return pts
    theta = math.radians(ang)
    sin_half = math.sin(theta / 2.0)
    if abs(sin_half) < 1e-9:
        return pts
    r = abs(d / (2.0 * sin_half))
    h_c = d / (2.0 * math.tan(theta / 2.0))
    mx, my = (sx + ex) / 2.0, (sy + ey) / 2.0
    cx = mx - h_c * (dy / d)
    cy = my + h_c * (dx / d)
    a0 = math.atan2(sy - cy, sx - cx)
    steps = max(4, int(math.ceil(abs(ang) / 15.0)))
    for k in range(1, steps):
        a = a0 + theta * (k / steps)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    # Include exact 0/90/180/270 deg cardinal extrema inside the sweep
    for card in (0.0, math.pi / 2.0, math.pi, -math.pi / 2.0):
        delta = (card - a0) % (2.0 * math.pi)
        if theta > 0 and 0.0 < delta < theta:
            pts.append((cx + r * math.cos(card), cy + r * math.sin(card)))
        elif theta < 0:
            neg_delta = delta - 2.0 * math.pi
            if theta < neg_delta < 0.0:
                pts.append((cx + r * math.cos(card), cy + r * math.sin(card)))
    return pts


def path_points_mm(path_arr: list[Any]) -> list[tuple[float, float]]:
    """Extract (x_mm, y_mm) vertices from an EasyEDA Pro path array."""
    pts: list[tuple[float, float]] = []
    if not isinstance(path_arr, list) or not path_arr:
        return pts
    # Handle nested polygon list [[x0, y0, "L", ...]]
    if isinstance(path_arr[0], list):
        for sub in path_arr:
            pts.extend(path_points_mm(sub))
        return pts
    i = 0
    if isinstance(path_arr[0], (int, float)) and len(path_arr) >= 2:
        pts.append((path_arr[0] * MIL_TO_MM, path_arr[1] * MIL_TO_MM))
        i = 2
    while i < len(path_arr):
        tok = path_arr[i]
        if tok == "L":
            i += 1
            while i + 1 < len(path_arr) and isinstance(path_arr[i], (int, float)):
                pts.append((path_arr[i] * MIL_TO_MM, path_arr[i + 1] * MIL_TO_MM))
                i += 2
        elif tok == "ARC":
            i += 1
            while i + 2 < len(path_arr) and isinstance(path_arr[i], (int, float)):
                ang = float(path_arr[i])
                ex, ey = float(path_arr[i + 1]) * MIL_TO_MM, float(path_arr[i + 2]) * MIL_TO_MM
                if pts:
                    pts.extend(_arc_points_mm(pts[-1][0], pts[-1][1], ex, ey, ang)[1:])
                else:
                    pts.append((ex, ey))
                i += 3
        elif tok == "CIRCLE" and i + 3 < len(path_arr):
            cx, cy, r = (
                float(path_arr[i + 1]) * MIL_TO_MM,
                float(path_arr[i + 2]) * MIL_TO_MM,
                abs(float(path_arr[i + 3])) * MIL_TO_MM,
            )
            pts.extend([(cx - r, cy), (cx + r, cy), (cx, cy - r), (cx, cy + r)])
            i += 4
        elif tok == "R" and i + 4 < len(path_arr):
            x, y, w, h = path_arr[i + 1 : i + 5]
            pts.extend(
                [
                    (x * MIL_TO_MM, y * MIL_TO_MM),
                    ((x + w) * MIL_TO_MM, (y + h) * MIL_TO_MM),
                ]
            )
            i += 5
        else:
            i += 1
    return pts


def pcb_components(doc: EdaDocument) -> dict[str, dict[str, Any]]:
    """Return {designator: {'id': cid, 'comp': body, 'attrs': {...}}} from a PCB doc."""
    attrs: dict[str, dict[str, Any]] = {}
    for _, body in doc.iter_type("ATTR"):
        pid = body.get("parentId") or body.get("groupId")
        if pid:
            attrs.setdefault(str(pid), {})[body.get("key", "")] = body.get("value")
    out: dict[str, dict[str, Any]] = {}
    for cid, body in doc.iter_type("COMPONENT"):
        ca = attrs.get(cid, {})
        des = ca.get("Designator")
        if des:
            out[str(des)] = {"id": cid, "comp": body, "attrs": ca}
    return out


def pcb_pad_nets(doc: EdaDocument) -> dict[tuple[str, str], str]:
    """Return {(comp_id, pad_num): net_name} from PCB PAD_NET records."""
    out: dict[tuple[str, str], str] = {}
    for rid, body in doc.iter_type("PAD_NET"):
        try:
            parts = json.loads(rid)
        except Exception:
            continue
        if isinstance(parts, list) and len(parts) >= 3:
            comp_id = str(parts[1])
            pad_num = str(parts[2])
            out[(comp_id, pad_num)] = str(body.get("padNet") or "")
    return out


def arc_bbox_mm(body: dict[str, Any]) -> tuple[float, float, float, float]:
    """Return exact (min_x, min_y, max_x, max_y) in EasyEDA mm for an ARC record, including half-width."""
    sx = float(body["startX"]) * MIL_TO_MM
    sy = float(body["startY"]) * MIL_TO_MM
    ex = float(body["endX"]) * MIL_TO_MM
    ey = float(body["endY"]) * MIL_TO_MM
    ang = float(body.get("angle") or 0.0)
    half_w = float(body.get("width") or 0.0) * MIL_TO_MM / 2.0
    if abs(ang) >= 360.0 - 1e-6 and "centerX" in body and "centerY" in body:
        cx = float(body["centerX"]) * MIL_TO_MM
        cy = float(body["centerY"]) * MIL_TO_MM
        r = math.hypot(sx - cx, sy - cy) + half_w
        return (cx - r, cy - r, cx + r, cy + r)
    pts = _arc_points_mm(sx, sy, ex, ey, ang)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs) - half_w, min(ys) - half_w, max(xs) + half_w, max(ys) + half_w)

