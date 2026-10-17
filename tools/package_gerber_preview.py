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


def run_drc_gate(working_pcb: Path, output: Path) -> tuple[int, dict]:
    """Run the release-pipeline DRC command verbatim and verify its report.

    Returns (exit_code, parsed report counts). Tolerates the documented
    non-zero exit; aborts (fail-closed) on any deviation from the baseline.
    """
    result = subprocess.run(
        [
            str(KICAD_CLI), "pcb", "drc", "--refill-zones", "--save-board",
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


def write_drc_gate_note(output: Path, exit_code: int, counts: dict) -> None:
    output.write_text(
        "DRC gate ran with the release-pipeline command verbatim "
        "(kicad-cli pcb drc --refill-zones --save-board --exit-code-violations "
        "--severity-all); this packaging pass tolerates its non-zero exit "
        "instead of aborting, because the documented 4 H6/H7 courtyard-warning "
        "baseline (PRODUCTION.md §1.1, round 6 A-1) makes that command exit "
        "non-zero by design. Zone fills were still refilled and saved to the "
        "work copy, so the gerber export below plots current fills.\n"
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
    args = parser.parse_args()
    date = args.date

    if not KICAD_CLI.exists():
        raise SystemExit(f"KiCad CLI not found: {KICAD_CLI}")
    if not IMPEDANCE.exists():
        raise SystemExit(f"Impedance requirements document not found: {IMPEDANCE}")

    # Fail fast on a drifted BOM/CPL snapshot (same as the pipeline).
    gmp.check_bom_cpl_drift()

    output_dir = ROOT / f"fabrication/jlcdfm_preview_{date}"
    with tempfile.TemporaryDirectory() as temp_name:
        temp = Path(temp_name)
        checks, gerbers, drill, package = (temp / n for n in ("checks", "gerbers", "drill", "package"))
        for directory in (checks, gerbers, drill, package):
            directory.mkdir()

        # Refill/save only a disposable board copy: a package build must never
        # mutate the authoritative PCB just because stored zone fills changed.
        working_pcb = temp / PCB.name
        shutil.copy2(PCB, working_pcb)
        shutil.copy2(PRO, temp / PRO.name)
        shutil.copy2(ROOT / "fp-lib-table", temp / "fp-lib-table")
        shutil.copytree(ROOT / "libraries", temp / "libraries")

        # Refresh the tracked BOM/CPL snapshot before any check can abort.
        gmp.run([sys.executable, str(ROOT / "tools/generate_jlc_bom_cpl.py")], output=checks / "bom_cpl.txt")

        # ERC gate, verbatim pipeline command.
        gmp.run([
            str(KICAD_CLI), "sch", "erc", "--exit-code-violations", "--severity-all",
            "--output", str(checks / "erc.rpt"), str(SCH),
        ])

        # DRC: same command, tolerated exit, fail-closed baseline check.
        drc_exit, counts = run_drc_gate(working_pcb, checks / "drc.rpt")
        write_drc_gate_note(checks / "drc_gate_note.txt", drc_exit, counts)

        # Every AUDITS gate, transcripts kept.
        for audit in AUDITS:
            gmp.run([sys.executable, str(ROOT / "tools" / audit)], output=checks / f"{Path(audit).stem}.txt")
        for report in checks.iterdir():
            if report.is_file():
                gmp.normalize_generated_timestamps(report, date)

        # Export gerbers + Excellon drill from the disposable board copy.
        gmp.run([
            str(KICAD_CLI), "pcb", "export", "gerbers", "--board-plot-params",
            "--check-zones", "--output", str(gerbers) + "/", str(working_pcb),
        ])
        gmp.run([
            str(KICAD_CLI), "pcb", "export", "drill", "--format", "excellon",
            "--excellon-units", "mm", "--excellon-separate-th",
            "--generate-map", "--map-format", "gerberx2",
            "--generate-report", "--report-path", str(drill / "PCIe_to_M2_drill_report.txt"),
            "--output", str(drill) + "/", str(working_pcb),
        ])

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

        full_archive = temp / f"PCIe_to_M2_GERBER_DRILL_PREVIEW_{date}.zip"
        dfm_archive = temp / f"PCIe_to_M2_JLC_DFM_UPLOAD_{date}.zip"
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
            "kicad_version": subprocess.check_output([str(KICAD_CLI), "--version"], text=True).strip(),
            "drc_gate": {
                "ran": True,
                "command": "kicad-cli pcb drc --refill-zones --save-board --exit-code-violations --severity-all",
                "exit_code": drc_exit,
                "nonzero_exit_tolerated": drc_exit != 0,
                "violations_reported": counts["violations"],
                "warning_entries_observed": counts["warnings"],
                "unconnected_pads": counts["unconnected"],
                "footprint_errors": counts["footprint_errors"],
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
                ),
            },
            "audits_ran": len(AUDITS),
            "source": {PCB.name: gmp.sha256(PCB), SCH.name: gmp.sha256(SCH)},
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
                    "purpose": "complete manufacturing preview including the impedance requirements document",
                    "sha256": gmp.sha256(full_archive),
                },
                dfm_archive.name: {
                    "purpose": "JLC online CAM/DFM upload; Gerber, Gerber job and split PTH/NPTH drill files only",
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
