#!/usr/bin/env python3
"""Run release checks and build a traceable, non-released manufacturing preview."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile


from kicad_runtime import kicad_cli

ROOT = Path(__file__).resolve().parents[1]
KICAD_CLI = kicad_cli()
PCB = ROOT / "PCIe_to_M2.kicad_pcb"
SCH = ROOT / "PCIe_to_M2.kicad_sch"
PRO = ROOT / "PCIe_to_M2.kicad_pro"
IMPEDANCE = ROOT / "docs/production/IMPEDANCE_REQUIREMENTS.md"
AUDITS = (
    "verify_schematic_pcb_parity.py",
    "verify_export_ready.py",
    "audit_external_pinmap.py",
    "audit_documented_bom.py",
    "audit_buck_footprint_thermal.py",
    "verify_outline_sync.py",
    "audit_reference_continuity.py",
    "audit_high_speed_lengths.py",
    "audit_j1_dummy_no_copper.py",
    "audit_j2_orientation.py",
    "verify_2280_adapter_sync.py",
    "verify_j2_library_equivalence.py",
    "verify_lib_footprint_equivalence.py",
    "audit_manufacturing_claims.py",
    "audit_jlc_dfm_constraints.py",
    "audit_document_drift.py",
    "audit_body_envelope.py",
    "audit_bom_cpl_drift.py",
    "audit_announce_invariants.py",
    "audit_announce_modification.py",
    # Regenerate the three hand-assembly SVGs and cross-check
    # every LCSC C-number against HAND_ASSEMBLY_MANUAL.md, so a stale drawing
    # or a part-number drift fails the release instead of shipping to assembly.
    "generate_hand_assembly_drawings.py",
)

# Design root files that must be explicitly declared (not derivable from git).
DESIGN_ROOT_FILES = (
    "PCIe_to_M2.kicad_pro",
    "PCIe_to_M2.kicad_sch",
    "PCIe_to_M2.kicad_pcb",
    "SPEC-PCIE-to-M.2.dxf",
    "fp-lib-table",
)

def _derive_formal_inputs() -> tuple[str, ...]:
    """Derive the formal inputs list from git-tracked files.

    Design root files are explicit constants. All other inputs are derived
    from git ls-files so that a documentation restructure cannot silently
    desync the manifest from the repo (the 2026-09-30 fff14f2 restructure
    left 11 phantom entries and 7 unlisted files until this fix).

    Returns a tuple of relative paths (str), not Path objects, matching
    the original FORMAL_INPUTS contract.
    """
    import subprocess
    try:
        tracked = subprocess.check_output(
            ["git", "ls-files"], cwd=ROOT, text=True
        ).splitlines()
    except (subprocess.CalledProcessError, FileNotFoundError):
        tracked = []

    docs = sorted(p for p in tracked if p.startswith("docs/") and p.endswith((".md", ".svg")))
    libs = sorted(p for p in tracked if p.startswith("libraries/") and p.endswith(".kicad_mod"))
    # Also include libraries/Custom.pretty/ and libraries/Production.pretty/
    # explicitly in case git ls-files misses untracked-but-essential files.
    for lib_dir in ("libraries/Custom.pretty", "libraries/Production.pretty"):
        lib_path = ROOT / lib_dir
        if lib_path.is_dir():
            for f in sorted(lib_path.glob("*.kicad_mod")):
                rel = f.relative_to(ROOT).as_posix()
                if rel not in libs:
                    libs.append(rel)
    libs.sort()

    return DESIGN_ROOT_FILES + tuple(docs) + tuple(libs)

FORMAL_INPUTS = _derive_formal_inputs()

VERIFICATION_TOOLS = (
    "tools/kicad_runtime.py",
    "tools/generate_manufacturing_preview.py",
    "tools/generate_jlc_bom_cpl.py",
    "tools/export_mechanical_dxf.py",
    "tools/mechanical_dxf_template.dxf",
    "tools/add_j1_bevel_inner_keepout.py",
    "tools/apply_jlc_dfm_constraints.py",
    "tools/apply_jlc_dfm_round2.py",
    "tools/apply_jlc_dfm_round3.py",
    "tools/apply_jlc_dfm_round4.py",
    "tools/apply_jlc_dfm_round5.py",
    "tools/package_gerber_preview.py",
    *(f"tools/{audit}" for audit in AUDITS),
)

# Shared manifest inputs: the packaging pass (tools/package_gerber_preview.py)
# must record these verbatim, so both manifest builders read one source here
# instead of each keeping a copy that can drift.
FIRST_BOARD_ORDER_BLOCKERS = [
    "order lock to JLC04161H-3313, 1 oz outer / 0.5 oz inner copper, and 85-ohm +/-20% controlled impedance (the free impedance-control tier; confirm the exact delivered meaning on the final order page)",
    "surface finish: ENIG 1 µin soft gold (project-lead choice of 2026-09-08 to stay inside the 2-4 layer ENIG coupon; 2 µin carries an extra plating fee). Soft gold of either thickness does not meet the PCIe CEM hard-gold insertion-durability requirement, so this board is a low-insertion-count first prototype only",
    "J1 gold-finger 30-degree bevel within the 1.60 mm inner-layer maximum keep-out band, and green solder mask",
    "one assembly route closed per docs/production/ASSEMBLY_ROUTES.md: JLC SMT with an approved removable panel that does not touch J1 plus server-side BOM/CPL preview, or PCB-only with BOM, assembly method, and pre-power checks explicitly approved",
]

PRODUCTION_RELEASE_GATES_AFTER_FIRST_BOARD = [
    "incoming-board edge-thickness screening against the PCIe 1.44..1.70 mm range",
    "first-board electrical and mechanical tests including the M.2 M-key 2280 MT7916 target and the 2260-to-2280 printed adapter",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


BOM_CPL_DIR = ROOT / "bom" / "jlc_preview_current"
SAVED_CPL = BOM_CPL_DIR / "PCIe_to_M2_current_jlc_cpl_preview.csv"
SAVED_BOM = BOM_CPL_DIR / "PCIe_to_M2_current_jlc_bom_preview.csv"
CPL_DRIFT_REFS = ("CSS1", "U1", "L1", "J2", "CIN1", "CBOOT1", "CCOMP1", "RCOMP1")
# The tracked JLC-facing CPL includes this verified server model correction;
# raw KiCad placement remains separately captured in the front export.
CPL_ROTATION_OVERRIDES = {"U1": "270.000000"}


def check_bom_cpl_drift() -> None:
    """Detect a stale BOM/CPL preview snapshot before running the release checks.

    R7-② root cause: bom/jlc_preview_current/ was originally a gitignored,
    regeneratable local snapshot; if the PCB moves a component (or a footprint
    edit changes the exported position) without regenerating the preview, an
    auditor or an order can read coordinates that no longer match the current
    PCB.  This self-check compares the saved CPL preview against a fresh
    kicad-cli position export for the drift-sensitive references and exits
    non-zero when they disagree.

    As of 2026-09-18 (anonsaber 039f734) the four key preview files are tracked
    in git via .gitignore exceptions; the snapshot is now a versioned
    deliverable with pcb_sha256/schematic_sha256 binding in the JSON check
    file.  This pipeline-level check stays lenient on a missing snapshot
    (no-op: the pipeline regenerates the baseline below it) so a fresh clone
    still runs; the strict missing-snapshot FAIL lives in the standalone gate
    tools/audit_bom_cpl_drift.py (non-first-init context).  A tracked
    snapshot that drifts from the PCB always fails here.
    """
    if not SAVED_CPL.exists():
        return
    with SAVED_CPL.open(newline="", encoding="utf-8-sig") as stream:
        saved = {
            row["Designator"]: (row["Mid X"], row["Mid Y"], row["Layer"], row["Rotation"])
            for row in csv.DictReader(stream)
        }
    with tempfile.TemporaryDirectory() as tmp_dir:
        raw = Path(tmp_dir) / "fresh-pos.csv"
        subprocess.run(
            [
                str(KICAD_CLI), "pcb", "export", "pos", "--format", "csv",
                "--units", "mm", "--side", "front", "--exclude-dnp",
                "-o", str(raw), str(PCB),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        with raw.open(newline="", encoding="utf-8-sig") as stream:
            fresh = {row["Ref"]: row for row in csv.DictReader(stream)}
    drift = []
    for ref in CPL_DRIFT_REFS:
        if ref not in saved:
            drift.append(f"{ref}: missing from saved CPL preview")
            continue
        if ref not in fresh:
            drift.append(f"{ref}: missing from fresh PCB position export")
            continue
        sx, sy, sl, sr = saved[ref]
        fx, fy = fresh[ref]["PosX"], fresh[ref]["PosY"]
        fr = CPL_ROTATION_OVERRIDES.get(ref, fresh[ref]["Rot"])
        if (sx, sy, sl, sr) != (fx, fy, "Top", fr):
            drift.append(
                f"{ref}: saved=({sx},{sy},{sl},{sr}) fresh=({fx},{fy},Top,{fr})"
            )
    if drift:
        raise SystemExit(
            "Stale BOM/CPL preview snapshot detected (regenerate with "
            "tools/generate_jlc_bom_cpl.py before ordering):\n  "
            + "\n  ".join(drift)
        )
    print(f"PASS: BOM/CPL preview snapshot fresh for {len(CPL_DRIFT_REFS)} drift refs")


def run(command: list[str], *, output: Path | None = None) -> None:
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    transcript = result.stdout + result.stderr
    if output is not None:
        output.write_text(transcript, encoding="utf-8")
    if result.returncode:
        print(transcript, end="", file=sys.stderr)
        raise SystemExit(f"Release check failed: {' '.join(command)}")


def normalize_generated_timestamps(path: Path, generated_date: str) -> None:
    """Remove tool-run time from text outputs without changing manufacturing data."""
    text = path.read_text(encoding="utf-8")
    text = re.sub(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})",
        f"{generated_date}T00:00:00+00:00",
        text,
    )
    text = re.sub(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}",
        f"{generated_date}T00:00:00",
        text,
    )
    text = re.sub(
        r"date \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}",
        f"date {generated_date} 00:00:00",
        text,
    )
    path.write_text(text, encoding="utf-8")


def write_deterministic_zip(target: Path, paths: list[Path]) -> None:
    with zipfile.ZipFile(target, "w") as bundle:
        for path in sorted(paths):
            info = zipfile.ZipInfo(path.name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, path.read_bytes())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=dt.date.today().isoformat())
    args = parser.parse_args()

    if not KICAD_CLI.exists():
        raise SystemExit(f"KiCad CLI not found: {KICAD_CLI}")
    if not IMPEDANCE.exists():
        raise SystemExit(f"Impedance requirements document not found: {IMPEDANCE}")

    # R7-②: fail fast on a drifted BOM/CPL snapshot (tracked deliverable since
    # 2026-09-18) before the DRC gate (whose pre-existing-warning check
    # historically masked regeneration).
    check_bom_cpl_drift()

    output_dir = ROOT / f"fabrication/jlcdfm_preview_{args.date}"
    with tempfile.TemporaryDirectory() as temp_name:
        temp = Path(temp_name)
        checks = temp / "checks"
        gerbers = temp / "gerbers"
        drill = temp / "drill"
        package = temp / "package"
        for directory in (checks, gerbers, drill, package):
            directory.mkdir()

        # Refill/save only a disposable board copy.  A preview build must never
        # mutate the authoritative PCB merely because stored zone fills changed.
        working_pcb = temp / PCB.name
        shutil.copy2(PCB, working_pcb)
        # KiCad resolves net classes and DRC minima from the same-basename
        # project file.  Without it a temporary PCB silently falls back to
        # generic defaults and reports hundreds of false PCIe violations.
        shutil.copy2(PRO, temp / PRO.name)
        shutil.copy2(ROOT / "fp-lib-table", temp / "fp-lib-table")
        shutil.copytree(ROOT / "libraries", temp / "libraries")

        # R7-②: refresh the BOM/CPL snapshot (tracked deliverable since
        # 2026-09-18) before any gate that can abort the pipeline (DRC
        # currently exits non-zero on the documented H6/H7 baseline), so a
        # stale snapshot can never outlive a PCB edit.  Fail fast with
        # check_bom_cpl_drift() above when an already-saved snapshot no
        # longer matches the PCB.
        run([sys.executable, str(ROOT / "tools/generate_jlc_bom_cpl.py")], output=checks / "bom_cpl.txt")
        run(
            [
                str(KICAD_CLI), "sch", "erc", "--exit-code-violations", "--severity-all",
                "--output", str(checks / "erc.rpt"), str(SCH),
            ]
        )
        run(
            [
                str(KICAD_CLI), "pcb", "drc", "--refill-zones", "--save-board",
                "--exit-code-violations", "--severity-all", "--output", str(checks / "drc.rpt"),
                str(working_pcb),
            ]
        )
        for audit in AUDITS:
            run([sys.executable, str(ROOT / "tools" / audit)], output=checks / f"{Path(audit).stem}.txt")
        for report in checks.iterdir():
            if report.is_file():
                normalize_generated_timestamps(report, args.date)

        run(
            [
                str(KICAD_CLI), "pcb", "export", "gerbers", "--board-plot-params",
                "--check-zones", "--output", str(gerbers) + "/", str(working_pcb),
            ]
        )
        run(
            [
                str(KICAD_CLI), "pcb", "export", "drill", "--format", "excellon",
                "--excellon-units", "mm", "--excellon-separate-th",
                "--generate-map", "--map-format", "gerberx2",
                "--generate-report", "--report-path", str(drill / "PCIe_to_M2_drill_report.txt"),
                "--output", str(drill) + "/", str(working_pcb),
            ]
        )

        for source in gerbers.iterdir():
            if source.is_file():
                shutil.copy2(source, package / source.name)
        for source in drill.glob("*.drl"):
            shutil.copy2(source, package / source.name)
        shutil.copy2(IMPEDANCE, package / IMPEDANCE.name)
        for generated in package.iterdir():
            if generated.suffix.lower() in {".gbr", ".gbrjob", ".drl"}:
                normalize_generated_timestamps(generated, args.date)

        full_archive = temp / f"PCIe_to_M2_GERBER_DRILL_PREVIEW_{args.date}.zip"
        dfm_archive = temp / f"PCIe_to_M2_JLC_DFM_UPLOAD_{args.date}.zip"
        package_files = [path for path in package.iterdir() if path.is_file()]
        dfm_files = [
            path for path in package_files
            if path.suffix.lower() in {".gbr", ".gbrjob", ".drl"}
        ]
        write_deterministic_zip(full_archive, package_files)
        write_deterministic_zip(dfm_archive, dfm_files)

        manifest = {
            "status": "PREVIEW_ONLY_NOT_RELEASED",
            "generated_date": args.date,
            "kicad_version": subprocess.check_output([str(KICAD_CLI), "--version"], text=True).strip(),
            "source": {
                PCB.name: sha256(PCB),
                SCH.name: sha256(SCH),
            },
            "formal_inputs": {
                name: sha256(ROOT / name) for name in FORMAL_INPUTS
            },
            "verification_tools": {
                name: sha256(ROOT / name) for name in VERIFICATION_TOOLS
            },
            "checks": {path.name: sha256(path) for path in sorted(checks.iterdir())},
            "bom_cpl": {
                path.name: sha256(path)
                for path in sorted((ROOT / "bom/jlc_preview_current").iterdir())
                if path.is_file()
            },
            "package": {path.name: sha256(path) for path in sorted(package.iterdir())},
            "archives": {
                full_archive.name: {
                    "purpose": "complete manufacturing preview including the impedance requirements document",
                    "sha256": sha256(full_archive),
                },
                dfm_archive.name: {
                    "purpose": "JLC online CAM/DFM upload; Gerber, Gerber job and split PTH/NPTH drill files only",
                    "sha256": sha256(dfm_archive),
                    "files": [path.name for path in sorted(dfm_files)],
                },
            },
            "first_board_order_blockers": FIRST_BOARD_ORDER_BLOCKERS,
            "production_release_gates_after_first_board": PRODUCTION_RELEASE_GATES_AFTER_FIRST_BOARD,
        }
        (temp / "MANIFEST.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=True) + "\n", encoding="utf-8"
        )

        if output_dir.exists():
            shutil.rmtree(output_dir)
        shutil.copytree(temp, output_dir)

    print(f"PASS: manufacturing preview generated at {output_dir}")
    print(f"Manifest: {output_dir / 'MANIFEST.json'}")


if __name__ == "__main__":
    main()
