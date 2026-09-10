#!/usr/bin/env python3
"""Generate self-checking hand-assembly drawings from the formal KiCad PCB."""

from __future__ import annotations

import csv
import html
import os
import re
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PCB = ROOT / "PCIe_to_M2.kicad_pcb"
OUT = ROOT / "docs/assets/assembly"
KICAD_CLI = Path(os.environ.get(
    "PCIE_M2_KICAD_CLI",
    "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli",
))

EXPECTED_REFS = {
    "C1", "C2", "C3", "C4", "CBOOT1", "CCOMP1", "CIN1", "CIN2",
    "COUT1", "COUT2", "CSS1", "DACT1", "J2", "L1", "RACT1",
    "RCOMP1", "REN1", "RFB1", "RFB2", "RPEDET1", "U1",
}

EXPECTED_CNUMS = {
    "C1": "C76637", "C2": "C76637", "C3": "C282519", "C4": "C282519",
    "CBOOT1": "C282519", "CCOMP1": "C1613", "CIN1": "C5449000",
    "CIN2": "C5449000", "COUT1": "C76637", "COUT2": "C76637",
    "CSS1": "C282519", "DACT1": "C84267", "J2": "C601195",
    "L1": "C3002639", "RACT1": "C4190", "RCOMP1": "C22797",
    "REN1": "C25803", "RFB1": "C23242", "RFB2": "C23352",
    "RPEDET1": "C23162", "U1": "C259730",
}

POWER_MARKERS = [
    (1, "REN1", 2.2, 2.0),
    (2, "COUT1", 13.6, 1.2),
    (3, "COUT2", 18.2, 1.2),
    (4, "L1", 13.4, 7.2),
    (5, "RPEDET1", 20.2, 4.6),
    (6, "CBOOT1", 2.4, 9.8),
    (7, "CSS1", 13.4, 10.2),
    (8, "U1", 5.0, 14.0),
    (9, "CCOMP1", 15.0, 13.2),
    (10, "RCOMP1", 15.2, 16.6),
    (11, "CIN1", 1.3, 18.0),
    (12, "CIN2", 1.3, 21.0),
    (13, "RFB1", 6.8, 22.0),
    (14, "RFB2", 10.2, 22.0),
    (15, "RACT1", 3.0, 25.6),
    (16, "DACT1", 9.0, 25.6),
]

CONNECTOR_MARKERS = [
    (17, "J2", 27.0, 15.0),
    (18, "C1", 33.2, 4.5),
    (19, "C2", 37.2, 4.5),
    (20, "C3", 41.2, 4.5),
    (21, "C4", 45.2, 4.5),
]


def export_inputs(tmp: Path) -> tuple[str, dict[str, tuple[float, float]]]:
    base = tmp / "front.svg"
    pos = tmp / "front.csv"
    subprocess.run([
        str(KICAD_CLI), "pcb", "export", "svg", "--mode-single",
        "--page-size-mode", "2", "--exclude-drawing-sheet", "--fit-page-to-board",
        "--layers", "F.Cu,F.Silkscreen,F.Fabrication,User.Drawings,Edge.Cuts",
        "--output", str(base), str(PCB),
    ], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([
        str(KICAD_CLI), "pcb", "export", "pos", "--format", "csv", "--units", "mm",
        "--side", "front", "--exclude-dnp", "-o", str(pos), str(PCB),
    ], check=True, stdout=subprocess.DEVNULL)

    with pos.open(newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    components = {
        row["Ref"]: (float(row["PosX"]), -float(row["PosY"]))
        for row in rows if row["Ref"] in EXPECTED_REFS
    }
    if set(components) != EXPECTED_REFS:
        missing = sorted(EXPECTED_REFS - set(components))
        extra = sorted(set(components) - EXPECTED_REFS)
        raise SystemExit(f"Assembly reference mismatch: missing={missing}, extra={extra}")

    content = base.read_text(encoding="utf-8")
    body_match = re.search(r"<desc>.*?</desc>(.*)</svg>\s*$", content, re.S)
    if not body_match:
        raise SystemExit("Cannot extract KiCad SVG body")
    return body_match.group(1), components


def marker(number: int, ref: str, label_x: float, label_y: float,
           components: dict[str, tuple[float, float]]) -> str:
    target_x, target_y = components[ref]
    return f"""
      <line x1="{label_x}" y1="{label_y}" x2="{target_x}" y2="{target_y}" class="leader"/>
      <circle cx="{label_x}" cy="{label_y}" r="0.48" class="marker"/>
      <text x="{label_x}" y="{label_y + 0.18}" class="marker-text">{number}</text>
    """


def page_start(title: str, view_box: str) -> list[str]:
    return [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view_box}" role="img">',
        f'<title>{html.escape(title)}</title>',
        '<style>',
        '  .title { font: 700 22px Arial, sans-serif; fill: #172033; }',
        '  .note { font: 15px Arial, sans-serif; fill: #334155; }',
        '  .panel { fill: #fff; stroke: #94a3b8; stroke-width: 1.5; }',
        '  .leader { stroke: #0369a1; stroke-width: 0.12; }',
        '  .marker { fill: #fff; stroke: #0369a1; stroke-width: 0.14; }',
        '  .marker-text { font: 700 0.48px Arial, sans-serif; fill: #0c4a6e; text-anchor: middle; }',
        '  .warn { fill: #b91c1c; font: 700 15px Arial, sans-serif; }',
        '</style>',
        '<rect width="100%" height="100%" fill="#f8fafc"/>',
        f'<text x="30" y="38" class="title">{html.escape(title)}</text>',
    ]


def write_overview(body: str) -> None:
    lines = page_start("PCIe-to-M.2 hand assembly - front/component side", "0 0 1400 760")
    lines += [
        '<text x="30" y="62" class="note">Orient the board exactly as shown: M.2 socket at upper-left; PCIe fingers at the lower edge.</text>',
        '<rect x="30" y="130" width="1340" height="520" rx="4" class="panel"/>',
        '<text x="45" y="105" class="title">Blue box: power/LED detail</text>',
        '<text x="430" y="105" class="title">J2 opens RIGHT toward the M.2 support holes</text>',
        '<g transform="translate(45 140) scale(13.25)">', body, '</g>',
        '<rect x="48" y="142" width="292" height="365" fill="none" stroke="#0369a1" stroke-width="3"/>',
        '<text x="650" y="690" class="title">J1: PCB edge fingers - DO NOT SOLDER</text>',
        '<text x="650" y="716" class="warn">Keep solder, flux and scratches off the gold fingers.</text>',
        '</svg>',
    ]
    (OUT / "PCIe_to_M2_HAND_ASSEMBLY_OVERVIEW.svg").write_text("\n".join(lines), encoding="utf-8")


def write_detail(body: str, components: dict[str, tuple[float, float]], filename: str,
                 title: str, crop: tuple[float, float, float, float], markers: list[tuple[int, str, float, float]],
                 footer: str) -> None:
    crop_x, crop_y, crop_w, crop_h = crop
    lines = page_start(title, "0 0 900 980")
    lines += [
        '<text x="30" y="64" class="note">Blue numbered circles map directly to the table in HAND_ASSEMBLY_MANUAL.md.</text>',
        '<rect x="25" y="82" width="850" height="840" rx="4" class="panel"/>',
        f'<svg x="35" y="92" width="830" height="810" viewBox="{crop_x} {crop_y} {crop_w} {crop_h}" preserveAspectRatio="xMidYMid meet">',
        body,
    ]
    lines.extend(marker(*entry, components) for entry in markers)
    lines += [
        '</svg>',
        f'<text x="30" y="952" class="warn">{html.escape(footer)}</text>',
        '</svg>',
    ]
    (OUT / filename).write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    if not KICAD_CLI.exists():
        raise SystemExit(f"KiCad CLI not found: {KICAD_CLI}")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp_dir:
        body, components = export_inputs(Path(tmp_dir))
    write_overview(body)
    write_detail(
        body, components, "PCIe_to_M2_HAND_ASSEMBLY_POWER_DETAIL.svg",
        "Power and activity LED placement detail", (0, 0, 22, 27), POWER_MARKERS,
        "U1 exposed pad must be soldered to GND. DACT1 polarity is mandatory.",
    )
    write_detail(
        body, components, "PCIe_to_M2_HAND_ASSEMBLY_CONNECTOR_DETAIL.svg",
        "M.2 connector and local decoupling placement detail", (19, 0, 33, 27),
        CONNECTOR_MARKERS,
        "J2 pin-1 end is at the TOP of this view; socket opening faces RIGHT.",
    )
    manual = (ROOT / "docs/production/HAND_ASSEMBLY_MANUAL.md").read_text(encoding="utf-8")
    rows = dict(re.findall(
        r"^\|\s*\d+\s*\|\s*`([^`]+)`\s*\|.*?\|\s*`(C\d+)`\s*\|",
        manual,
        re.M,
    ))
    if rows != EXPECTED_CNUMS:
        missing = sorted(set(EXPECTED_CNUMS) - set(rows))
        extra = sorted(set(rows) - set(EXPECTED_CNUMS))
        mismatch = {
            ref: {"manual": rows.get(ref), "expected": cnum}
            for ref, cnum in EXPECTED_CNUMS.items() if rows.get(ref) != cnum
        }
        raise SystemExit(
            f"Assembly manual BOM mismatch: missing={missing}, extra={extra}, mismatch={mismatch}"
        )
    print(f"PASS: generated assembly drawings for {len(EXPECTED_REFS)} fitted references")


if __name__ == "__main__":
    main()
