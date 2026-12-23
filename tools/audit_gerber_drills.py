#!/usr/bin/env python3
"""Read-only Gerber / Excellon drill audit for PCIe_to_M2_native.

Verifies exported EasyEDA Pro manufacturing outputs (ZIP or extracted directory):
1. All 3 mechanical mounting/standoff holes are present with correct plating & diameter:
   - H3: PTH  Ø3.20 mm at (85.100, -14.000) mm (EasyEDA Y-up coordinates)
   - H4: NPTH Ø3.40 mm at (92.000,  -8.000) mm
   - H5: NPTH Ø3.40 mm at (92.000, -20.000) mm
2. Both J2 official-library Layer-12 locating cutouts (e151/e152) are exported as
   actual NPTH drills (not missing, not plated PTH, and not only BoardOutline milling):
   - J2.e151: NPTH Ø1.10 mm at (26.850, -24.000) mm (Δ from H3 = (-58.250, -10.000) mm)
   - J2.e152: NPTH Ø1.60 mm at (26.850,  -4.000) mm (Δ from H3 = (-58.250, +10.000) mm)

Handles arbitrary global coordinate origin offsets by anchoring on H3 (unique Ø3.20 mm
PTH hole) and verifying exact relative (ΔX, ΔY) geometry in standard Cartesian Y-up
coordinates (catching accidental mirroring as well as missing or misclassified holes).
"""

from __future__ import annotations

import argparse
import io
import math
import re
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path

POS_TOL_MM = 0.08
DIAM_TOL_MM = 0.06

# Expected mechanical & J2 locating holes in EasyEDA Pro Y-up coordinates (mm),
# verified directly against PCIe_to_M2_native/pcb/PCB1.epcb2.
ANCHOR_H3 = ("H3", 85.100, -14.000, 3.200, "PTH")
EXPECTED_HOLES = [
    ("H3", 85.100, -14.000, 3.200, "PTH"),
    ("H4", 92.000, -8.000, 3.400, "NPTH"),
    ("H5", 92.000, -20.000, 3.400, "NPTH"),
    ("J2.e151", 26.850, -24.000, 1.100, "NPTH"),
    ("J2.e152", 26.850, -4.000, 1.600, "NPTH"),
]


@dataclass(frozen=True)
class DrillHit:
    x_mm: float
    y_mm: float
    diam_mm: float
    kind: str  # "NPTH", "PTH", "UNKNOWN", or "GKO_CIRCLE"
    source: str


def _parse_excellon_coord(raw: str, unit_scale: float, zero_mode: str, int_digits: int, dec_digits: int) -> float:
    if "." in raw:
        return float(raw) * unit_scale
    sign = -1.0 if raw.startswith("-") else 1.0
    digits = raw.lstrip("+-")
    if not digits:
        return 0.0
    total = int_digits + dec_digits
    if zero_mode == "LZ":
        # Leading zeros kept, trailing zeros omitted -> pad right to total digits
        digits = digits.ljust(total, "0")
        val = int(digits) / (10 ** dec_digits)
    else:
        # TZ (default in EasyEDA Pro): trailing zeros kept, leading zeros omitted
        val = int(digits) / (10 ** dec_digits)
    return sign * val * unit_scale


def parse_excellon(text: str, kind: str, source: str) -> list[DrillHit]:
    """Parse an Excellon drill file into a list of DrillHit records in mm."""
    unit_scale = 1.0  # 1.0 for mm, 25.4 for inch
    zero_mode = "TZ"
    int_digits, dec_digits = 3, 3
    tools: dict[str, float] = {}
    current_tool: str | None = None
    cur_x: float | None = None
    cur_y: float | None = None
    hits: list[DrillHit] = []

    tool_def_re = re.compile(r"^(T0*\d+)(?:[FS]\d+(?:\.\d+)?)*C([0-9.]+)")
    tool_sel_re = re.compile(r"^(T0*\d+)\b")
    coord_re = re.compile(r"^(?:G05)?(?:X([+-]?[0-9.]+))?(?:Y([+-]?[0-9.]+))?$")
    fmt_comment_re = re.compile(r"FILE_FORMAT\s*=\s*(\d+)\s*:\s*(\d+)", re.IGNORECASE)

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith(";"):
            m_fmt = fmt_comment_re.search(line)
            if m_fmt:
                int_digits, dec_digits = int(m_fmt.group(1)), int(m_fmt.group(2))
            continue

        upper = line.upper()
        if upper.startswith("METRIC"):
            unit_scale = 1.0
            if "LZ" in upper:
                zero_mode = "LZ"
            elif "TZ" in upper:
                zero_mode = "TZ"
            m_zeros = re.search(r",(0+)\.(0+)", upper)
            if m_zeros:
                int_digits, dec_digits = len(m_zeros.group(1)), len(m_zeros.group(2))
            continue
        if upper.startswith("INCH"):
            unit_scale = 25.4
            if "LZ" in upper:
                zero_mode = "LZ"
            elif "TZ" in upper:
                zero_mode = "TZ"
            m_zeros = re.search(r",(0+)\.(0+)", upper)
            if m_zeros:
                int_digits, dec_digits = len(m_zeros.group(1)), len(m_zeros.group(2))
            continue

        m_def = tool_def_re.match(upper)
        if m_def:
            t_id = f"T{int(m_def.group(1)[1:])}"
            tools[t_id] = float(m_def.group(2)) * unit_scale
            continue

        if upper.startswith("T") and "C" not in upper:
            m_sel = tool_sel_re.match(upper)
            if m_sel:
                num = int(m_sel.group(1)[1:])
                current_tool = None if num == 0 else f"T{num}"
            continue

        if current_tool is None or current_tool not in tools:
            continue

        # Handle simple hit lines (X...Y...) and ignore routing G85 slots by taking start point if needed
        coord_part = upper.split("G85")[0]
        m_xy = coord_re.match(coord_part)
        if m_xy and (m_xy.group(1) is not None or m_xy.group(2) is not None):
            if m_xy.group(1) is not None:
                cur_x = _parse_excellon_coord(m_xy.group(1), unit_scale, zero_mode, int_digits, dec_digits)
            if m_xy.group(2) is not None:
                cur_y = _parse_excellon_coord(m_xy.group(2), unit_scale, zero_mode, int_digits, dec_digits)
            if cur_x is not None and cur_y is not None:
                hits.append(DrillHit(cur_x, cur_y, tools[current_tool], kind, source))

    return hits


def parse_gerber_circles(text: str, source: str) -> list[DrillHit]:
    """Detect full-circle arcs (G02/G03 with I/J) in a BoardOutline Gerber file."""
    unit_scale = 1.0
    int_digits, dec_digits = 4, 5
    cur_x = 0.0
    cur_y = 0.0
    circles: list[DrillHit] = []

    fs_re = re.compile(r"%FS[LT][AI]X(\d)(\d)Y(\d)(\d)\*%")
    cmd_re = re.compile(
        r"(?:G0?([123]))?(?:X([+-]?\d+))?(?:Y([+-]?\d+))?(?:I([+-]?\d+))?(?:J([+-]?\d+))?(?:D0?([123]))?\*"
    )

    def _gcoord(raw: str) -> float:
        return (int(raw) / (10 ** dec_digits)) * unit_scale

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("G04"):
            continue
        if "%MOMM*%" in line:
            unit_scale = 1.0
            continue
        if "%MOIN*%" in line:
            unit_scale = 25.4
            continue
        m_fs = fs_re.search(line)
        if m_fs:
            int_digits, dec_digits = int(m_fs.group(1)), int(m_fs.group(2))
            continue
        for m in cmd_re.finditer(line):
            g_mode, xs, ys, is_, js_, d_code = m.groups()
            if not any((xs, ys, is_, js_)):
                continue
            nx = _gcoord(xs) if xs is not None else cur_x
            ny = _gcoord(ys) if ys is not None else cur_y
            if d_code == "1" and g_mode in ("2", "3") and (is_ is not None or js_ is not None):
                i_mm = _gcoord(is_) if is_ is not None else 0.0
                j_mm = _gcoord(js_) if js_ is not None else 0.0
                r_mm = math.hypot(i_mm, j_mm)
                if r_mm >= 0.2 and math.hypot(nx - cur_x, ny - cur_y) <= 0.02:
                    cx = cur_x + i_mm
                    cy = cur_y + j_mm
                    circles.append(DrillHit(cx, cy, 2.0 * r_mm, "GKO_CIRCLE", source))
            cur_x, cur_y = nx, ny

    return circles


def classify_file(name: str, text: str) -> str | None:
    lower = name.lower()
    if lower.endswith((".drl", ".xln", ".exc")) or (
        lower.endswith(".txt") and ("M48" in text[:400] or "METRIC" in text[:400] or "INCH" in text[:400])
    ):
        if "npth" in lower or "non-plated" in lower or "non_plated" in lower:
            return "NPTH"
        if "pth" in lower or "plated" in lower:
            return "PTH"
        return "UNKNOWN"
    if lower.endswith((".gko", ".gm1", ".gm2")) or "boardoutline" in lower:
        return "GKO"
    return None


def load_files_from_zip(zip_path: Path) -> dict[str, str]:
    files: dict[str, str] = {}
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            files[info.filename] = zf.read(info.filename).decode("utf-8", errors="replace")
    return files


def load_files_from_dir(dir_path: Path) -> dict[str, str]:
    files: dict[str, str] = {}
    for p in sorted(dir_path.rglob("*")):
        if p.is_file():
            files[str(p.relative_to(dir_path))] = p.read_text(encoding="utf-8", errors="replace")
    return files


def audit_files(files: dict[str, str], label: str) -> tuple[bool, list[str]]:
    """Verify all expected mechanical & J2 NPTH locating holes in exported Gerber/Excellon files."""
    all_hits: list[DrillHit] = []
    drill_files: list[str] = []
    gko_files: list[str] = []

    for name, text in sorted(files.items()):
        kind = classify_file(name, text)
        if kind in ("NPTH", "PTH", "UNKNOWN"):
            drill_files.append(f"{name} ({kind})")
            all_hits.extend(parse_excellon(text, kind, name))
        elif kind == "GKO":
            gko_files.append(name)
            all_hits.extend(parse_gerber_circles(text, name))

    lines: list[str] = [
        "# Native Gerber / Excellon Drill Audit",
        "",
        f"Source: `{label}`",
        f"Drill files parsed ({len(drill_files)}): {', '.join(drill_files) or 'NONE'}",
        f"BoardOutline files scanned ({len(gko_files)}): {', '.join(gko_files) or 'NONE'}",
        "",
    ]

    if not drill_files:
        lines.append("Result: **FAIL** — no Excellon drill files found in Gerber archive/directory.")
        return False, lines

    # Anchor on H3 (unique Ø3.20 mm PTH hole) to remove any global origin offset
    _, ax_exp, ay_exp, ad_exp, _ = ANCHOR_H3
    h3_candidates = [
        h for h in all_hits
        if h.kind in ("PTH", "UNKNOWN") and math.isclose(h.diam_mm, ad_exp, abs_tol=DIAM_TOL_MM)
    ]
    if len(h3_candidates) != 1:
        lines.append(
            f"Result: **FAIL** — expected exactly 1 PTH anchor hole H3 (Ø{ad_exp:.2f} mm), "
            f"found {len(h3_candidates)}: {h3_candidates}"
        )
        return False, lines

    h3 = h3_candidates[0]
    offset_x = h3.x_mm - ax_exp
    offset_y = h3.y_mm - ay_exp
    lines.append(
        f"Anchor `H3` matched in `{h3.source}` at ({h3.x_mm:.3f}, {h3.y_mm:.3f}) mm "
        f"Ø{h3.diam_mm:.3f} mm -> origin offset = ({offset_x:+.3f}, {offset_y:+.3f}) mm"
    )
    lines.append("")

    findings: list[str] = []
    for name, ex, ey, ed, ekind in EXPECTED_HOLES:
        tx = ex + offset_x
        ty = ey + offset_y
        exact = [
            h for h in all_hits
            if h.kind == ekind
            and math.hypot(h.x_mm - tx, h.y_mm - ty) <= POS_TOL_MM
            and math.isclose(h.diam_mm, ed, abs_tol=DIAM_TOL_MM)
        ]
        if exact:
            m = exact[0]
            lines.append(
                f"- PASS `{name}` ({ekind} Ø{ed:.2f} mm): found in `{m.source}` at "
                f"({m.x_mm:.3f}, {m.y_mm:.3f}) mm Ø{m.diam_mm:.3f} mm"
            )
            continue

        # Diagnose misclassified / wrong-size / BoardOutline-milled / missing holes
        near_any = [
            h for h in all_hits
            if math.hypot(h.x_mm - tx, h.y_mm - ty) <= POS_TOL_MM
        ]
        if near_any:
            desc = ", ".join(
                f"{h.kind} Ø{h.diam_mm:.3f} mm in `{h.source}`" for h in near_any
            )
            msg = (
                f"`{name}` expected {ekind} Ø{ed:.2f} mm at ({tx:.3f}, {ty:.3f}) mm, "
                f"but found {desc}"
            )
            findings.append(msg)
            lines.append(f"- FAIL {msg}")
        else:
            msg = (
                f"`{name}` ({ekind} Ø{ed:.2f} mm) MISSING at expected ({tx:.3f}, {ty:.3f}) mm "
                f"(neither in NPTH/PTH drill nor BoardOutline circular cutout)"
            )
            findings.append(msg)
            lines.append(f"- FAIL {msg}")

    lines.append("")
    if findings:
        lines.append(f"Result: **FAIL** ({len(findings)} findings)")
        return False, lines

    lines.append(
        "Result: **PASS** — all 5 mechanical/locating holes verified (H3 PTH, H4/H5 NPTH, "
        "and J2 official Layer-12 locating cutouts e151 Ø1.10 mm & e152 Ø1.60 mm exported as NPTH drills)."
    )
    return True, lines


def run_self_test() -> int:
    """Verify parser and failure detection on synthetic EasyEDA Pro Excellon + GKO fixtures."""
    # Case 1: PASS with non-zero origin offset (+10.0, +30.0) mm
    pth_ok = "\n".join([
        "M48",
        ";FILE_FORMAT=3:3",
        "METRIC,TZ",
        "T01C3.200",
        "%",
        "T01",
        "X95100Y16000",  # H3: (85.1+10, -14+30) = (95.1, 16.0)
        "M30",
    ])
    npth_ok = "\n".join([
        "M48",
        ";FILE_FORMAT=3:3",
        "METRIC,TZ",
        "T01C3.400",
        "T02C1.100",
        "T03C1.600",
        "%",
        "T01",
        "X102000Y22000",  # H4: (92+10, -8+30) = (102, 22)
        "X102000Y10000",  # H5: (92+10, -20+30) = (102, 10)
        "T02",
        "X36850Y6000",    # J2.e151: (26.85+10, -24+30) = (36.85, 6.0)
        "T03",
        "X36850Y26000",   # J2.e152: (26.85+10, -4+30) = (36.85, 26.0)
        "M30",
    ])
    ok1, out1 = audit_files(
        {"Drill_PTH_Through.DRL": pth_ok, "Drill_NPTH_Through.DRL": npth_ok},
        "self-test-pass",
    )
    if not ok1:
        print("SELF-TEST FAIL (expected PASS):\n" + "\n".join(out1), file=sys.stderr)
        return 1

    # Case 2: FAIL when J2 locating cutouts only appear in BoardOutline .GKO (not NPTH.DRL)
    npth_missing_j2 = "\n".join([
        "M48",
        ";FILE_FORMAT=3:3",
        "METRIC,TZ",
        "T01C3.400",
        "%",
        "T01",
        "X102000Y22000",
        "X102000Y10000",
        "M30",
    ])
    gko_circles = "\n".join([
        "%MOMM*%",
        "%FSLAX45Y45*%",
        "G75*",
        "X3740000Y600000D02*",
        "G02X3740000Y600000I-55000J0D01*",  # center (36.85, 6.0), r=0.55 -> Ø1.10 mm
        "X3765000Y2600000D02*",
        "G02X3765000Y2600000I-80000J0D01*",  # center (36.85, 26.0), r=0.80 -> Ø1.60 mm
        "M02*",
    ])
    ok2, out2 = audit_files(
        {
            "Drill_PTH_Through.DRL": pth_ok,
            "Drill_NPTH_Through.DRL": npth_missing_j2,
            "Gerber_BoardOutlineLayer.GKO": gko_circles,
        },
        "self-test-gko-only",
    )
    joined2 = "\n".join(out2)
    if ok2 or "GKO_CIRCLE" not in joined2:
        print("SELF-TEST FAIL (expected FAIL with GKO_CIRCLE diagnosis):\n" + joined2, file=sys.stderr)
        return 1

    # Case 3: FAIL when J2.e151 is misclassified as PTH
    pth_bad = pth_ok.replace("M30", "T02C1.100\nT02\nX36850Y6000\nM30")
    ok3, out3 = audit_files(
        {"Drill_PTH_Through.DRL": pth_bad, "Drill_NPTH_Through.DRL": npth_missing_j2},
        "self-test-pth-misclassified",
    )
    if ok3 or "but found PTH" not in "\n".join(out3):
        print("SELF-TEST FAIL (expected FAIL with PTH diagnosis):\n" + "\n".join(out3), file=sys.stderr)
        return 1

    print("audit_gerber_drills self-test: PASS (3/3 cases: valid NPTH + offset, GKO-only detection, PTH misclassification)")
    return 0


def audit_gerber_zip(zip_path: Path) -> tuple[bool, list[str]]:
    return audit_files(load_files_from_zip(zip_path), str(zip_path))


def audit_gerber_zip_bytes(data: bytes, label: str = "in-memory Gerber ZIP") -> tuple[bool, list[str]]:
    files: dict[str, str] = {}
    with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            files[info.filename] = zf.read(info.filename).decode("utf-8", errors="replace")
    return audit_files(files, label)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--gerber-zip", type=Path, help="Path to exported EasyEDA Pro Gerber ZIP")
    group.add_argument("--gerber-dir", type=Path, help="Path to extracted Gerber/Excellon directory")
    group.add_argument("--self-test", action="store_true", help="Run built-in parser & diagnosis self-tests")
    args = ap.parse_args()

    if args.self_test:
        return run_self_test()

    if args.gerber_zip is not None:
        if not args.gerber_zip.is_file():
            print(f"FAIL: Gerber ZIP not found: {args.gerber_zip}", file=sys.stderr)
            return 2
        ok, lines = audit_gerber_zip(args.gerber_zip)
    else:
        if not args.gerber_dir.is_dir():
            print(f"FAIL: Gerber directory not found: {args.gerber_dir}", file=sys.stderr)
            return 2
        ok, lines = audit_files(load_files_from_dir(args.gerber_dir), str(args.gerber_dir))

    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
