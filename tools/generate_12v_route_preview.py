#!/usr/bin/env python3
"""Generate a clean board-only preview of the formal inner-layer 12 V route."""

from pathlib import Path
import argparse
import html
import sys

KICAD_SITE = Path(
    "/Applications/KiCad/KiCad.app/Contents/Frameworks/"
    "Python.framework/Versions/3.9/lib/python3.9/site-packages"
)
sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402
from kicad_net_names import find_net, net_of


COLORS = {
    pcbnew.In1_Cu: "#D9485F",
    pcbnew.In2_Cu: "#2563A6",
}


def xy(point):
    return (pcbnew.ToMM(point.x), pcbnew.ToMM(point.y))


def points_attribute(points):
    return " ".join(f"{x:.4f},{y:.4f}" for x, y in points)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pcb", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.pcb.resolve()))
    outline = pcbnew.SHAPE_POLY_SET()
    if not board.GetBoardPolygonOutlines(outline, False):
        raise RuntimeError("Unable to build board outline")
    chain = outline.Outline(0)
    outline_points = [xy(chain.CPoint(index)) for index in range(chain.PointCount())]

    tracks = []
    all_vias = []
    for item in board.Tracks():
        if net_of(item) != "+12V":
            continue
        if isinstance(item, pcbnew.PCB_VIA):
            all_vias.append(xy(item.GetPosition()))
        elif item.GetLayer() in COLORS:
            tracks.append(
                (
                    item.GetLayer(),
                    xy(item.GetStart()),
                    xy(item.GetEnd()),
                    pcbnew.ToMM(item.GetWidth()),
                )
            )

    endpoint_keys = {
        (round(position[0], 3), round(position[1], 3))
        for _, start, end, _ in tracks
        for position in (start, end)
    }
    vias = [
        position
        for position in all_vias
        if (round(position[0], 3), round(position[1], 3)) in endpoint_keys
    ]

    svg = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="380" viewBox="0 0 110 38">',
        '<rect width="110" height="38" fill="#FFFFFF"/>',
        f'<polygon points="{points_attribute(outline_points)}" fill="#F8FAFC" stroke="#334155" stroke-width="0.18"/>',
    ]
    for layer, start, end, width in tracks:
        color = COLORS[layer]
        svg.append(
            f'<line x1="{start[0]:.4f}" y1="{start[1]:.4f}" '
            f'x2="{end[0]:.4f}" y2="{end[1]:.4f}" stroke="{color}" '
            f'stroke-width="{width:.3f}" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    for x, y in vias:
        svg.append(
            f'<circle cx="{x:.4f}" cy="{y:.4f}" r="0.42" fill="#FFFFFF" '
            'stroke="#111827" stroke-width="0.18"/>'
        )

    title = html.escape("12V INNER ROUTE")
    svg.extend(
        [
            f'<text x="82" y="3.0" font-family="Arial,sans-serif" font-size="1.8" fill="#111827">{title}</text>',
            '<line x1="82" y1="5" x2="86" y2="5" stroke="#D9485F" stroke-width="0.8"/>',
            '<text x="87" y="5.6" font-family="Arial,sans-serif" font-size="1.5" fill="#111827">In1.Cu</text>',
            '<line x1="96" y1="5" x2="100" y2="5" stroke="#2563A6" stroke-width="0.8"/>',
            '<text x="101" y="5.6" font-family="Arial,sans-serif" font-size="1.5" fill="#111827">In2.Cu</text>',
            '</svg>',
        ]
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(svg) + "\n")


if __name__ == "__main__":
    main()
