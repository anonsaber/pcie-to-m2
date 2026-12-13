#!/usr/bin/env python3
"""Package a Gerber + Excellon preview by re-running the release checks.

Why this tool exists
--------------------
tools/generate_manufacturing_preview.py is the release preview builder. Its
DRC step runs through run(), which aborts the pipeline on any non-zero exit
(PRODUCTION.md §1.1, round 6 ⑪ A-1). The documented 4 H6/H7 courtyard-warning
baseline makes that command exit non-zero by design, so the release pipeline
currently stops at its own DRC gate and never reaches the export step -- which
means there is no first-class way to ship a gerber preview at all.

This tool mirrors the pipeline step for step and reuses its helpers, changing
exactly one thing: it runs the same DRC command verbatim (so checks/drc.rpt is
the real report and zone fills are refilled and saved back to the disposable
work copy) but tolerates that one non-zero exit instead of aborting. The
manifest records the deviation explicitly in a drc_gate block. Everything else
-- ERC, the BOM/CPL drift check, every AUDITS gate, gerber export, drill
export, deterministic ZIPs -- runs unchanged.

Fail-closed baseline (§6.3)
--------------------------
Tolerance is not "ignore the exit code". The report must reproduce the
documented baseline exactly: 0 errors, 0 unconnected pads, 0 footprint
errors, and every reported violation a warning matching the adjudicated
4-item H6/H7 baseline. Any other report shape aborts this pass rather than
packaging a board whose rule-check state changed.

--panel mode (route A)
----------------------
With --panel the source is the 99.3 x 70.25 mm top-edge panel from
fabrication/panel_top_edge/, so the JLC DFM upload can carry the 32 mm process
edge on the M.2/J2 side (docs/production/TOP_EDGE_PANEL_PLAN.md).

Panel mode deliberately avoids every zone repour. The main board's inner GND
pours (GND_L2 on In1.Cu, GND_L3 on In2.Cu) are drawn 0.5 mm past the board
frame in all four directions -- the standard KiCad pour technique, so the frame
normally clips the overhang. On the 70 mm panel nothing clips it, so any
repour fills about 0.5 mm of GND into the process strip (Gerber Y +0.500),
which breaks "no copper in the process strip on any layer" (AGENTS.md hard
guardrail; see also docs/NEGATIVE_RESULTS.md). Panel mode therefore drops --refill-zones/--save-board from the
DRC gate and --check-zones from the gerber export; both gates then operate on
the zone fills stored in the board, which were copied verbatim from the main
board and are strip-clean. The exact command used is recorded in the manifest.

Measured on the no-repour path: the DRC report still reproduces the documented
4 violations / 4 warnings / 0 unconnected / 0 footprint errors baseline, and
every copper layer plots to Gerber Ymax 0.0000 mm. Panel mode also fails
closed if a copper layer plots past Gerber Y = 0 (copper in the strip) or if
Edge.Cuts fails to reach the far end of the strip (which would make a clean
copper result untrustworthy).

Route A stays BLOCKED: packaging a panel is a capability, not a PASS
condition. The five TOP_EDGE_PANEL_PLAN.md §4 conditions are unaffected.

Output is a local, gitignored artifact under fabrication/ -- never commit it.
It is PREVIEW_ONLY_NOT_RELEASED, not a released production package.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# This tool lives next to the pipeline it mirrors, so a plain import reuses
# every helper, path constant and manifest input from one source.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_manufacturing_preview as gmp  # noqa: E402

ROOT = gmp.ROOT
KICAD_CLI = gmp.KICAD_CLI
PCB, SCH, PRO, IMPEDANCE = gmp.PCB, gmp.SCH, gmp.PRO, gmp.IMPEDANCE
AUDITS = gmp.AUDITS
FORMAL_INPUTS = gmp.FORMAL_INPUTS
VERIFICATION_TOOLS = gmp.VERIFICATION_TOOLS

# The adjudicated warning baseline this pass is allowed to tolerate. Both
# numbers come from PRODUCTION.md §1.1 (round 6 ⑪ A-1), not from a guess:
# H6 and H7 are npth_inside_courtyard warnings on J2, each reported as one
# violation entry whose second line reads "Local override; warning".
EXPECTED_DRC_VIOLATIONS = 4
EXPECTED_DRC_WARNINGS = 4
EXPECTED_UNCONNECTED = 0
EXPECTED_FOOTPRINT_ERRORS = 0

# --panel mode sources. Kept next to the shared constants above so both modes'
# inputs are visible in one place.
PANEL_DIR = ROOT / "fabrication" / "panel_top_edge"
PANEL_PCB = PANEL_DIR / "panel.kicad_pcb"
PANEL_PRO = PANEL_DIR / "panel.kicad_pro"
# Panel-specific checks depend on a generated panel and therefore do not run
# in the bare-board AUDITS list.
PANEL_AUDITS = ("verify_panel_outline.py",)

# AGENTS.md hard guardrail + docs/NEGATIVE_RESULTS.md: no copper in the process strip on ANY layer. Gerber Y is
# negated KiCad Y, so the strip (KiCad Y in [-32, 0)) is Gerber Y in (0, +32].
# Tolerance is not a rounding fudge: Gerber stores 6 decimals, so a value
# within this bound cannot have been rounded up out of a genuine 0.
COPPER_YMAX_TOLERANCE_MM = 0.00005
# The strip must be 32.0 mm wide; a truncated Edge.Cuts would make a clean
# copper result meaningless, so verify the frame actually reaches it.
PROCESS_EDGE_STRIP_MM = 32.0


def _gerber_layer(name: str, header: str) -> str:
    """Classify a Gerber file as 'copper' or 'profile' for this check.

    Primary source is the %TF.FileFunction attribute KiCad stamps in the
    header, which is authoritative and independent of the naming scheme the
    board's own title produced (the panel's files are 'panel-In1_Cu.gbr',
    so a bare suffix match on '_In1_Cu' never fires). Falls back to the
    filename so a hand-edited or differently-stamped file is still placed.
    """
    ff = re.search(r"TF\.FileFunction,([A-Za-z]+)", header)
    if ff:
        word = ff.group(1).lower()
        if word == "copper":
            return "copper"
        if word == "profile":
            return "profile"
    lowered = name.lower()
    if any(tok in lowered for tok in ("f_cu", "b_cu", "in1_cu", "in2_cu")):
        return "copper"
    if "edge_cuts" in lowered or lowered.endswith(".gm1"):
        return "profile"
    return "unknown"


def _gerber_divisor(header: str) -> int | None:
    """Decimal divisor of the plot's Y coordinates, from the %FSLA format.

    The R-extension format string is %FSLA[XY][ID]<int><dec>[XY][ID]<int><dec>:
    each axis carries an optional I/D decimal-format indicator followed by two
    digits (integer count, decimal count). KiCad plots %FSLAX46Y46, i.e. 4
    integer + 6 decimal on both axes, so the Y divisor is 10**6. The second
    axis is matched positionally (the pair after the second [XY][ID]) rather
    than by a loose "digits" pattern, which otherwise binds the X axis and
    silently rescales the result. Read, not assumed: a wrong exponent would
    let a genuine 0.5 mm of copper in the strip read as 0.0005 mm.
    """
    m = re.search(r"FSLA[XY][ID]?(\d)(\d)[XY][ID]?(\d)(\d)", header)
    return 10 ** int(m.group(4)) if m else None


def verify_no_copper_in_process_strip(gerbers: Path, strip_mm: float) -> dict:
    """Fail closed unless the panel plots copper-free across the process strip.

    Classifies each Gerber file by layer kind, strips the %TF/%TD metadata
    lines so header text can never be mistaken for geometry, then plots the
    Y extents of every data-mode coordinate in mm. Copper must stay at
    Gerber Y <= 0 and Edge.Cuts must reach Gerber Y = strip_mm, so the
    "no copper in the strip" claim is demonstrated against the exported plot
    rather than asserted against the zone outlines. An unclassifiable or
    unparseable export fails the build instead of producing a silent PASS.
    """
    layers: dict[str, tuple[str, float, float]] = {}
    unparseable: list[str] = []

    # Intentional F.Cu optical fiducials (FID1-FID3, TOP_EDGE_PANEL_PLAN.md §2/§4)
    # KiCad (12.0, -27.0), (87.3, -27.0), (12.0, -5.0) -> Gerber Y = -KiCad_Y.
    allowed_fcu_fiducials = ((12.0, 27.0), (87.3, 27.0), (12.0, 5.0))
    fiducial_tol_mm = 0.05
    matched_fiducials: set[tuple[float, float]] = set()

    for gbr in sorted(gerbers.glob("*.gbr")):
        text = gbr.read_text(encoding="latin-1")
        lines = text.splitlines()
        header = "\n".join(line for line in lines if line.startswith("%"))
        body = "\n".join(line for line in lines if not line.startswith("%"))

        div = _gerber_divisor(header)
        kind = _gerber_layer(gbr.name, header)
        coords = [(int(x), int(y)) for x, y in re.findall(r"X(-?\d+)Y(-?\d+)", body)]
        if div is None or not coords:
            unparseable.append(f"{gbr.name} ({kind or 'unclassified'})")
            continue
        is_fcu = kind == "copper" and ("F_Cu" in gbr.name or "L1,Top" in header)
        if is_fcu:
            filtered_y = []
            for x_raw, y_raw in coords:
                x_mm, y_mm = x_raw / div, y_raw / div
                if y_mm > COPPER_YMAX_TOLERANCE_MM:
                    hit = next(
                        (fc for fc in allowed_fcu_fiducials
                         if abs(x_mm - fc[0]) <= fiducial_tol_mm and abs(y_mm - fc[1]) <= fiducial_tol_mm),
                        None,
                    )
                    if hit is not None:
                        matched_fiducials.add(hit)
                        continue
                filtered_y.append(y_mm)
            layers[gbr.name] = (kind, max(filtered_y) if filtered_y else float("-inf"), min(c[1] for c in coords) / div)
        else:
            layers[gbr.name] = (kind, max(c[1] for c in coords) / div, min(c[1] for c in coords) / div)

    if not layers:
        raise SystemExit(
            "panel gerber export produced no parseable gerber files; the "
            f"no-copper claim is unverified. Unparseable: {unparseable}"
        )

    copper_ymax = {n: ymax for n, (kind, ymax, _) in layers.items() if kind == "copper"}
    if not copper_ymax:
        raise SystemExit(
            "panel gerber export produced no identifiable copper layer; the "
            "no-copper claim is unverified. Layers seen: "
            f"{sorted(f'{n}={k}' for n, (k, _, _) in layers.items())}; "
            f"unparseable: {unparseable}"
        )

    worst = max(copper_ymax.values())
    if worst > COPPER_YMAX_TOLERANCE_MM:
        worst_file = max(copper_ymax, key=lambda n: copper_ymax[n])
        raise SystemExit(
            "copper plotted into the process strip on the panel "
            f"({worst_file} Gerber Ymax {worst:.6f} mm > "
            f"{COPPER_YMAX_TOLERANCE_MM} mm tolerance) -- violates "
            "AGENTS.md hard guardrail (see docs/NEGATIVE_RESULTS.md). A zone repour was almost certainly "
            "triggered; panel mode must not repour."
        )

    edge_name = next((n for n, (k, _, _) in layers.items() if k == "profile"), None)
    edge_ymax = layers[edge_name][1] if edge_name else float("-inf")
    if edge_ymax < strip_mm - COPPER_YMAX_TOLERANCE_MM:
        raise SystemExit(
            "panel Edge.Cuts does not reach the process edge "
            f"({edge_name or 'no profile gerber'} Gerber Ymax "
            f"{edge_ymax:.6f} mm < {strip_mm} mm) -- the copper-free "
            "result above would cover no strip."
        )

    # Fail closed unless ALL 3 built-in fiducials (FID1-FID3) were actually
    # matched in the F.Cu plot: a renamed, moved or missing fiducial would
    # otherwise leave its copper in the strip and be silently attributed to
    # a no-longer-matched coordinate.  TOP_EDGE_PANEL_PLAN.md §2 lists the
    # 3 fiducials as the sole permitted copper exception.
    missing_fiducials = sorted(set(allowed_fcu_fiducials) - matched_fiducials)
    if missing_fiducials:
        raise SystemExit(
            f"expected {len(allowed_fcu_fiducials)} built-in F.Cu fiducials "
            f"(FID1-FID3, TOP_EDGE_PANEL_PLAN.md §2) but only matched "
            f"{len(matched_fiducials)} at the whitelisted coordinates; "
            f"missing (Gerber mm): {missing_fiducials}.  A fiducial that "
            "moved or vanished makes the whitelist above incomplete, so the "
            "no-copper result can no longer be trusted."
        )

    return {
        "copper_ymax_mm": {n: round(y, 6) for n, y in sorted(copper_ymax.items())},
        "copper_ymax_worst_mm": round(worst, 6),
        "copper_ymax_tolerance_mm": COPPER_YMAX_TOLERANCE_MM,
        "edge_cuts_y_max_mm": round(edge_ymax, 6),
        "process_edge_strip_mm": strip_mm,
        "layers_classified": {n: k for n, (k, _, _) in sorted(layers.items())},
        "matched_fcu_fiducials_gerber_mm": sorted(list(p) for p in matched_fiducials),
        "unparseable_files": unparseable,
    }


def run_drc_gate(working_pcb: Path, output: Path, refill_zones: bool) -> tuple[int, dict]:
    """Run the release-pipeline DRC command verbatim and verify its report.

    Returns (exit_code, parsed report counts). Tolerates the documented
    non-zero exit; aborts (fail-closed) on any deviation from the baseline.
    refill_zones=False (panel mode) drops --refill-zones/--save-board so the
    gate runs on the stored zone fills instead of repouring into the
    0.5 mm pour overhang that would otherwise land in the process strip.
    """
    drc_flags = ["--refill-zones", "--save-board"] if refill_zones else []
    result = subprocess.run(
        [
            str(KICAD_CLI), "pcb", "drc", *drc_flags,
            "--exit-code-violations", "--severity-all",
            "--output", str(output), str(working_pcb),
        ],
        capture_output=True, text=True,
    )
    report = output.read_text(encoding="utf-8")

    def summary(label: str) -> int:
        match = re.search(rf"\*\* Found (\d+) {label}", report)
        if not match:
            raise SystemExit(
                f"drc.rpt does not state '{label}' (fail-closed, §6.3):\n{report}"
            )
        return int(match.group(1))

    counts = {
        "violations": summary("DRC violations"),
        "warnings": report.count("Local override; warning"),
        "unconnected": summary("unconnected pads"),
        "footprint_errors": summary("Footprint errors"),
    }
    if not (
        result.returncode != 0
        and counts["violations"] == EXPECTED_DRC_VIOLATIONS
        and counts["warnings"] == EXPECTED_DRC_WARNINGS
        and counts["unconnected"] == EXPECTED_UNCONNECTED
        and counts["footprint_errors"] == EXPECTED_FOOTPRINT_ERRORS
    ):
        raise SystemExit(
            "DRC did not reproduce the documented baseline "
            f"(exit={result.returncode}, violations={counts['violations']}, "
            f"warnings={counts['warnings']}, unconnected={counts['unconnected']}, "
            f"footprint_errors={counts['footprint_errors']}; documented baseline is "
            f"{EXPECTED_DRC_VIOLATIONS} warnings, 0 errors, 0 unconnected, 0 "
            "footprint errors):\n" + report
        )
    return result.returncode, counts


def write_drc_gate_note(output: Path, exit_code: int, counts: dict, refill_zones: bool) -> None:
    zone_sentence = (
        "Zone fills were still refilled and saved to the work copy, so the "
        "gerber export below plots current fills.\n"
        if refill_zones
        else "Zone fills were NOT refilled: this is the top-edge panel, whose "
        "inner GND pours (GND_L2/GND_L3) outline 0.5 mm past the board frame, "
        "so a repour would fill that overhang into the process strip and break "
        "the no-copper requirement. The gerber export below therefore plots "
        "the fills stored in the board, which are a verbatim copy of the main "
        "board's and are strip-clean.\n"
    )
    output.write_text(
        "DRC gate ran with the release-pipeline command verbatim "
        f"{'with --refill-zones --save-board' if refill_zones else 'without --refill-zones/--save-board'} "
        "and --exit-code-violations --severity-all); this packaging pass "
        "tolerates its non-zero exit instead of aborting, because the "
        "documented 4 H6/H7 courtyard-warning baseline (PRODUCTION.md §1.1, "
        "round 6 A-1) makes that command exit non-zero by design. "
        f"{zone_sentence}"
        f"DRC exit code: {exit_code}\n"
        f"DRC violations reported: {counts['violations']} "
        f"({counts['warnings']} warning entries, 0 errors, "
        f"{counts['unconnected']} unconnected pads, "
        f"{counts['footprint_errors']} footprint errors)\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--date", default=dt.date.today().isoformat(),
        help="ISO 8601 date for archive names, timestamp normalization and the manifest (default: today)",
    )
    parser.add_argument(
        "--panel", action="store_true",
        help=(
            "Package the 99.3 x 70.25 mm top-edge panel "
            "(fabrication/panel_top_edge/) instead of the bare main board, so "
            "the JLC DFM upload carries the 32 mm process edge. Drops "
            "--refill-zones/--save-board from the DRC gate and --check-zones "
            "from the gerber export so no zone is repoured, then verifies no "
            "copper plots into the process strip (AGENTS.md hard guardrail). Route A "
            "stays BLOCKED: this is a packaging capability, not a PASS "
            "condition."
        ),
    )
    args = parser.parse_args()
    date = args.date
    panel = args.panel

    if panel:
        for audit in PANEL_AUDITS:
            result = subprocess.run([sys.executable, str(ROOT / "tools" / audit)], cwd=ROOT)
            if result.returncode:
                raise SystemExit(f"Panel audit {audit} failed; refusing to package the panel")

    if not KICAD_CLI.exists():
        raise SystemExit(f"KiCad CLI not found: {KICAD_CLI}")
    if not IMPEDANCE.exists():
        raise SystemExit(f"Impedance requirements document not found: {IMPEDANCE}")
    if panel:
        for required in (PANEL_PCB, PANEL_PRO):
            if not required.exists():
                raise SystemExit(
                    f"{required} not found; run tools/generate_panel.py first "
                    "(panel mode fails closed rather than letting kicad-cli "
                    "auto-generate a default .kicad_pro, which would report "
                    "460 spurious rule errors against this board's geometry)"
                )

    # Fail fast on a drifted BOM/CPL snapshot (same as the pipeline). The
    # panel adds no components, so the main board's BOM/CPL is still the
    # authoritative snapshot in both modes.
    gmp.check_bom_cpl_drift()

    # Mode-specific sources and naming. Defaults keep the bare-board path
    # byte-identical to before this flag existed.
    source_pcb = PANEL_PCB if panel else PCB
    source_pro = PANEL_PRO if panel else PRO
    refill_zones = not panel
    tag = "PANEL_TOP_EDGE" if panel else ""
    prefix = f"PCIe_to_M2_{tag}_" if panel else "PCIe_to_M2_"
    output_dir = ROOT / (
        f"fabrication/jlcdfm_preview_{date}_panel" if panel
        else f"fabrication/jlcdfm_preview_{date}"
    )
    full_name = f"{prefix}GERBER_DRILL_PREVIEW_{date}.zip"
    dfm_name = f"{prefix}JLC_DFM_UPLOAD_{date}.zip"
    drill_report_name = f"{'panel_' if panel else 'PCIe_to_M2_'}drill_report.txt"

    with tempfile.TemporaryDirectory() as temp_name:
        temp = Path(temp_name)
        checks, gerbers, drill, package = (temp / n for n in ("checks", "gerbers", "drill", "package"))
        for directory in (checks, gerbers, drill, package):
            directory.mkdir()

        # Work on a disposable board copy: a package build must never mutate
        # the authoritative PCB just because stored zone fills changed. The
        # adjacent .kicad_pro pins the DRC rule set, so kicad-cli never falls
        # back to invented defaults.
        working_pcb = temp / source_pcb.name
        shutil.copy2(source_pcb, working_pcb)
        shutil.copy2(source_pro, temp / source_pro.name)
        shutil.copy2(ROOT / "fp-lib-table", temp / "fp-lib-table")
        shutil.copytree(ROOT / "libraries", temp / "libraries")

        # Refresh the tracked BOM/CPL snapshot before any check can abort. The
        # panel adds no components, so this stays the main board's snapshot in
        # both modes.
        gmp.run([sys.executable, str(ROOT / "tools/generate_jlc_bom_cpl.py")], output=checks / "bom_cpl.txt")

        # ERC gate, verbatim pipeline command. Schematic content is identical in
        # both modes (the panel adds no components), so it stays on the main
        # schematic.
        gmp.run([
            str(KICAD_CLI), "sch", "erc", "--exit-code-violations", "--severity-all",
            "--output", str(checks / "erc.rpt"), str(SCH),
        ])

        # DRC: same command, tolerated exit, fail-closed baseline check.
        # Panel mode omits --refill-zones/--save-board so no pour is re-run.
        drc_exit, counts = run_drc_gate(working_pcb, checks / "drc.rpt", refill_zones)
        write_drc_gate_note(checks / "drc_gate_note.txt", drc_exit, counts, refill_zones)

        # Every AUDITS gate, transcripts kept.
        for audit in AUDITS:
            gmp.run([sys.executable, str(ROOT / "tools" / audit)], output=checks / f"{Path(audit).stem}.txt")
        for report in checks.iterdir():
            if report.is_file():
                gmp.normalize_generated_timestamps(report, date)

        # Export gerbers + Excellon drill from the disposable board copy.
        # Bare-board mode repours (--check-zones) so the export plots current
        # fills. Panel mode deliberately drops --check-zones: the panel's inner
        # GND pours outline 0.5 mm past the frame, so repouring would fill that
        # overhang into the process strip. Without the flag the export plots
        # the fills stored in the board, which are a verbatim copy of the main
        # board's and are strip-clean.
        gerber_flags = ["--check-zones"] if refill_zones else []
        gmp.run([
            str(KICAD_CLI), "pcb", "export", "gerbers", "--board-plot-params",
            *gerber_flags, "--output", str(gerbers) + "/", str(working_pcb),
        ])
        gmp.run([
            str(KICAD_CLI), "pcb", "export", "drill", "--format", "excellon",
            "--excellon-units", "mm", "--excellon-separate-th",
            "--generate-map", "--map-format", "gerberx2",
            "--generate-report", "--report-path", str(drill / drill_report_name),
            "--output", str(drill) + "/", str(working_pcb),
        ])

        # Panel mode only: fail closed unless every copper layer stayed out of
        # the process strip and Edge.Cuts actually reached the far edge of it.
        strip_report = (
            verify_no_copper_in_process_strip(gerbers, PROCESS_EDGE_STRIP_MM)
            if panel else None
        )

        # Assemble the package and the two deterministic ZIPs.
        for source in gerbers.iterdir():
            if source.is_file():
                shutil.copy2(source, package / source.name)
        for source in drill.glob("*.drl"):
            shutil.copy2(source, package / source.name)
        shutil.copy2(IMPEDANCE, package / IMPEDANCE.name)
        for generated in package.iterdir():
            if generated.suffix.lower() in {".gbr", ".gbrjob", ".drl"}:
                gmp.normalize_generated_timestamps(generated, date)

        full_archive = temp / full_name
        dfm_archive = temp / dfm_name
        package_files = [path for path in package.iterdir() if path.is_file()]
        dfm_files = [
            path for path in package_files
            if path.suffix.lower() in {".gbr", ".gbrjob", ".drl"}
        ]
        gmp.write_deterministic_zip(full_archive, package_files)
        gmp.write_deterministic_zip(dfm_archive, dfm_files)

        manifest = {
            "status": "PREVIEW_ONLY_NOT_RELEASED",
            "generated_date": date,
            "mode": "panel_top_edge" if panel else "bare_board",
            "kicad_version": subprocess.check_output([str(KICAD_CLI), "--version"], text=True).strip(),
            "drc_gate": {
                "ran": True,
                "command": "kicad-cli pcb drc"
                + (" --refill-zones --save-board" if refill_zones else "")
                + " --exit-code-violations --severity-all",
                "exit_code": drc_exit,
                "nonzero_exit_tolerated": drc_exit != 0,
                "violations_reported": counts["violations"],
                "warning_entries_observed": counts["warnings"],
                "unconnected_pads": counts["unconnected"],
                "footprint_errors": counts["footprint_errors"],
                "zones_refilled": refill_zones,
                "reason": (
                    "documented H6/H7 courtyard warning baseline "
                    "(PRODUCTION.md §1.1, round 6 A-1) makes the "
                    "release-pipeline DRC gate exit non-zero by design; this "
                    "packaging pass runs the identical gate command and "
                    "tolerates that exit code instead of aborting, so the "
                    "refill/save/export steps still complete; the report is "
                    "verified to reproduce that baseline exactly "
                    "(4 warnings, 0 errors, 0 unconnected, 0 footprint "
                    f"errors), and gate status is separately established by "
                    f"the {len(AUDITS)}/{len(AUDITS)} AUDITS below"
                    + (
                        ". The gate reproduced that baseline WITHOUT "
                        "--refill-zones/--save-board, so no zone was repoured: "
                        "this is the top-edge panel, whose inner GND pours "
                        "(GND_L2/GND_L3) outline 0.5 mm past the board frame "
                        "(the standard KiCad pour technique), and a repour "
                        "would fill that overhang into the process strip and "
                        "violate the no-copper rule (AGENTS.md hard guardrail)"
                    )
                    if not refill_zones else ""
                ),
            },
            "process_edge": (
                {
                    "board_outline_mm": "99.3 x 70.25",
                    "strip_width_mm": PROCESS_EDGE_STRIP_MM,
                    "strip_side": "M.2/J2 side, opposite the J1 gold fingers",
                    "copper_free_verified": True,
                    "verified_by": "verify_no_copper_in_process_strip on the exported gerbers",
                    "repour_avoided": True,
                    "command_flags_omitted": ["--refill-zones", "--save-board", "--check-zones"],
                    "strip_check": strip_report,
                    "note": (
                        "Gerber Y is negated KiCad Y, so the strip (KiCad Y in "
                        "[-32, 0)) is Gerber Y in (0, +32]. All copper layers "
                        "stay at or below Gerber Y = 0; only Edge.Cuts reaches "
                        "the far edge. Verified on exported gerbers, not on "
                        "the zone outlines, so it covers both pours and "
                        "anything else that plots"
                    ),
                    "route_a_status": (
                        "BLOCKED -- packaging a panel is a capability, not a "
                        "PASS condition. docs/production/TOP_EDGE_PANEL_PLAN.md "
                        "section 4 remains 0/5 (item 2 is half-complete: the "
                        "drawing side done, the online-preview side outstanding). "
                        "This package is PREVIEW_ONLY_NOT_RELEASED and must not "
                        "be read as satisfying any section 4 condition"
                    ),
                }
                if panel else None
            ),
            "audits_ran": len(AUDITS),
            "source": {source_pcb.name: gmp.sha256(source_pcb), SCH.name: gmp.sha256(SCH)},
            "formal_inputs": {name: gmp.sha256(ROOT / name) for name in FORMAL_INPUTS},
            "verification_tools": {name: gmp.sha256(ROOT / name) for name in VERIFICATION_TOOLS},
            "checks": {path.name: gmp.sha256(path) for path in sorted(checks.iterdir())},
            "bom_cpl": {
                path.name: gmp.sha256(path)
                for path in sorted((ROOT / "bom/jlc_preview_current").iterdir())
                if path.is_file()
            },
            "package": {path.name: gmp.sha256(path) for path in sorted(package.iterdir())},
            "archives": {
                full_archive.name: {
                    "purpose": "complete manufacturing preview including the impedance requirements document"
                    + (" and the 32 mm top-edge process strip" if panel else ""),
                    "sha256": gmp.sha256(full_archive),
                },
                dfm_archive.name: {
                    "purpose": "JLC online CAM/DFM upload; Gerber, Gerber job and split PTH/NPTH drill files only"
                    + ("; panel geometry carries the process edge for JLC panel mode" if panel else ""),
                    "sha256": gmp.sha256(dfm_archive),
                    "files": [path.name for path in sorted(dfm_files)],
                },
            },
            "first_board_order_blockers": gmp.FIRST_BOARD_ORDER_BLOCKERS,
            "production_release_gates_after_first_board": gmp.PRODUCTION_RELEASE_GATES_AFTER_FIRST_BOARD,
        }
        (temp / "MANIFEST.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=True) + "\n", encoding="utf-8"
        )

        if output_dir.exists():
            shutil.rmtree(output_dir)
        shutil.copytree(temp, output_dir)

    print(f"PASS: gerber package generated at {output_dir}")
    print(f"Manifest: {output_dir / 'MANIFEST.json'}")
    for archive in (full_archive, dfm_archive):
        packaged = output_dir / archive.name
        print(
            f"  {packaged.name}  ({packaged.stat().st_size} bytes)  "
            f"sha256={gmp.sha256(packaged)}"
        )


if __name__ == "__main__":
    main()
