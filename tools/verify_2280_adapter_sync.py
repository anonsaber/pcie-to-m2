#!/usr/bin/env python3
"""Verify the 2280 adapter artifacts are on the authoritative 105.10 datum.

Authority chain (task 01a0a05b forensics, commit 77dba2c):
    locating-post line x = 26.85,  DIM.P == module_length - 1.75
    2280: DIM.P = 78.25  =>  tail-fix centre x = 26.85 + 78.25 = 105.10
    H3 (2260) is at x = 85.10, so the H3 -> 2280 centre span is exactly 20.0 mm.

This check covers everything that actually exists inside this repository:
  1. SPEC-PCIE-to-M.2.dxf  -- the PCB mechanical exchange drawing.
     It must carry H3 = (85.10, -14.00) and H4/H5 = x 92.00, and must NOT
     bake any 2280-adapter feature (x >= 100) into the PCB outline drawing.
  2. docs/assets/mechanical/m2_2260_to_2280_adapter.svg -- the only in-repo
     adapter-interface artifact. Calibrated against the PCB outline rectangle
     (x=80px -> 0mm, 10 px/mm), H3 must read 85.10 and the 2280 target 105.10,
     with a 20.0 mm span between them.
  3. docs/mechanical/M2_2260_TO_2280_ADAPTER.md -- the authoritative document.
     It must state 105.1000 and may only mention 104.0000 as superseded history.

The printed adapter body (STL/STEP) and any dedicated adapter DXF are NOT
stored in this repository; the script reports that explicitly instead of
pretending to verify them.

Exit code 0 = all checks pass.
"""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DXF = ROOT / "SPEC-PCIE-to-M.2.dxf"
SVG = ROOT / "docs/assets/mechanical/m2_2260_to_2280_adapter.svg"
DOC = ROOT / "docs/mechanical/M2_2260_TO_2280_ADAPTER.md"

TOL = 0.02  # mm

H3_X, H3_Y = 85.10, -14.00
H4 = (92.00, -20.00)
H5 = (92.00, -8.00)
TARGET_X = 105.10
SPAN = 20.0

failures: list[str] = []


def check(cond: bool, ok: str, bad: str) -> None:
    if cond:
        print(f"  PASS  {ok}")
    else:
        print(f"  FAIL  {bad}")
        failures.append(bad)


def near(a: float, b: float, tol: float = TOL) -> bool:
    return abs(a - b) <= tol


def read_dxf_records(path: Path) -> list[dict[str, str]]:
    """Split a DXF into records from one group-code-0 to the next (rule 6)."""
    lines = path.read_text(encoding="utf-8", errors="replace").split("\n")
    records: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    for i in range(0, len(lines) - 1, 2):
        code = lines[i].strip()
        value = lines[i + 1].strip()
        if code == "0":
            current = {"0": value}
            records.append(current)
        elif current is not None:
            current[code] = value
    return records


print("== 1. SPEC-PCIE-to-M.2.dxf (PCB mechanical exchange drawing) ==")
records = read_dxf_records(DXF)
circles = [r for r in records if r.get("0") == "CIRCLE"]
print(f"  entities scanned: {len(records)} records, {len(circles)} circles")

holes = []
for c in circles:
    holes.append((float(c["10"]), float(c["20"]), float(c["40"]), c.get("8", "?")))

h3 = next((h for h in holes if near(h[0], H3_X) and near(h[1], H3_Y)), None)
check(h3 is not None, f"H3 present at ({H3_X:.2f}, {H3_Y:.2f})", "H3 circle missing")
if h3:
    # DXF CIRCLE stores the radius; H3 is the M2.5 standoff with a Ø3.20 drill.
    check(near(h3[2], 1.60), "H3 radius 1.60 => Ø3.20 drill", f"H3 radius {h3[2]} != 1.60")
    check(h3[3] == "PTH", "H3 on layer PTH", f"H3 layer {h3[3]} != PTH")

for name, (hx, hy) in (("H4", H4), ("H5", H5)):
    found = any(near(h[0], hx) and near(h[1], hy) for h in holes)
    check(found, f"{name} present at ({hx:.2f}, {hy:.2f})", f"{name} circle missing")

far = [h for h in holes if h[0] >= 100.0]
check(
    not far,
    "no 2280-adapter feature baked into the PCB DXF (no hole x >= 100)",
    f"unexpected 2280 feature(s) in PCB DXF: {far}",
)

print("== 2. m2_2260_to_2280_adapter.svg (adapter interface sketch) ==")
tree = ET.parse(SVG)
root = tree.getroot()
ns = "{http://www.w3.org/2000/svg}"

rects = root.findall(f"{ns}rect")
board = next((r for r in rects if near(float(r.get("width", "0")), 993.0)), None)
if board is None:
    print("  FAIL  PCB outline rect (width=993 px) not found")
    failures.append("svg board rect missing")
    scale = None
else:
    x0 = float(board.get("x"))
    scale = float(board.get("width")) / 99.3  # px per mm
    print(f"  calibration: board rect x={x0:.0f}px, scale={scale:.4f} px/mm")

circles_svg = root.findall(f"{ns}circle")
print(f"  circles: {len(circles_svg)}")


def svg_cx(r_px: float, cx_px: float) -> float | None:
    if scale is None:
        return None
    return (cx_px - x0) / scale


h3c = next((c for c in circles_svg if near(float(c.get("r", "0")), 30.0)), None)
tgt = next((c for c in circles_svg if near(float(c.get("r", "0")), 22.0)), None)
h45 = [c for c in circles_svg if near(float(c.get("r", "0")), 17.0)]

if h3c is None:
    check(False, "", "svg H3 marker (r=30) not found")
else:
    xh3 = svg_cx(30.0, float(h3c.get("cx")))
    check(near(xh3, H3_X), f"H3 marker at x={xh3:.2f} mm", f"H3 marker x={xh3:.2f} != {H3_X}")

if tgt is None:
    check(False, "", "svg 2280 target marker (r=22) not found")
else:
    xt = svg_cx(22.0, float(tgt.get("cx")))
    check(near(xt, TARGET_X), f"2280 target at x={xt:.2f} mm", f"2280 target x={xt:.2f} != {TARGET_X}")
    if h3c is not None:
        span = (float(tgt.get("cx")) - float(h3c.get("cx"))) / scale
        check(near(span, SPAN), f"H3 -> 2280 span = {span:.2f} mm", f"span {span:.2f} mm != {SPAN}")

for c in h45:
    x = svg_cx(17.0, float(c.get("cx")))
    check(near(x, 92.0), f"H4/H5 marker at x={x:.2f} mm (unchanged)", f"H4/H5 marker x={x:.2f} != 92.00")

print("== 3. M2_2260_TO_2280_ADAPTER.md (authoritative document) ==")
text = DOC.read_text(encoding="utf-8")
check("105.1000" in text or "105.10" in text, "document states 105.10", "document lacks 105.10")
stale = [ln for ln in text.splitlines() if "104.0" in ln]
# A 104.0x mention is acceptable only when the same line frames it as superseded
# history / an explicitly forbidden value, never as a live datum.
SUPERSEDE_MARKERS = ("修正前", "已", "不得沿用", "旧的", "后记", "superseded")
bad_stale = [
    ln for ln in stale if not any(m in ln for m in SUPERSEDE_MARKERS)
]
check(
    not bad_stale,
    "104.00 appears only as superseded/forbidden history (if at all)",
    f"live 104.00 reference: {bad_stale}",
)

print("== 4. out-of-repo artifacts (reported, not verifiable here) ==")
import subprocess

tracked = subprocess.run(
    ["git", "ls-files"], cwd=ROOT, text=True, capture_output=True
).stdout.splitlines()
adapter_files = [
    f
    for f in tracked
    if re.search(r"(adapter|2260|2280)", f, re.I) and f.lower().endswith((".dxf", ".stl", ".step", ".stp", ".3mf"))
]
print("  tracked adapter DXF / printed-body model:", adapter_files or "NONE")
if not adapter_files:
    print("  NOTE  the 2280 adapter DXF and the printed body (STL/STEP) live outside this")
    print("        repository; their geometry must be produced from the 105.10 datum in")
    print("        docs/mechanical/M2_2260_TO_2280_ADAPTER.md. In-repo artifacts are in sync.")

print()
if failures:
    print(f"2280-adapter-sync: FAIL ({len(failures)} problem(s))")
    for f in failures:
        print(f"  - {f}")
    sys.exit(1)
print("2280-adapter-sync: PASS")
