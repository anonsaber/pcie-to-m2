#!/usr/bin/env python3
"""Gate 15 (R7-②): BOM/CPL preview snapshot drift self-check.

Root cause this gate closes: the saved BOM/CPL preview under
bom/jlc_preview_current/ was originally a gitignored, regeneratable snapshot.
If the PCB moves a component (or a footprint edit changes the exported
position) without regenerating the preview, an auditor or an order can read
coordinates that no longer match the current PCB -- exactly what the
7th-round auditor hit when they read a stale CSS1 position from the saved CPL.

As of 2026-09-18 (anonsabr 039f734) the four key preview files are tracked in
git via .gitignore exceptions; the snapshot is now a versioned deliverable with
pcb_sha256/schematic_sha256 binding in the JSON check file.  This gate's role
shifts from "detect stale local cache" to "detect tracked snapshot that
drifted from the current PCB" -- the comparison logic is unchanged.

As of 2026-09-30 (ec5ed07) a hash-freshness check was added: the gate now
also verifies that the SHA256 hashes stored in the snapshot JSON match the
current files on disk, catching the case where the snapshot JSON was edited
or the tracked files diverged without regenerating the snapshot.

Behavior:
  * Hash freshness check (Phase 1):
      - Snapshot JSON missing hashes  -> PASS (nothing to verify)
      - All hashes match              -> PASS
      - Any hash mismatch             -> FAIL (exit 1) listing each mismatch
  * CPL coordinate drift (Phase 2, original logic):
      - Saved snapshot missing  -> FAIL in a repo that already tracks it
      - Saved snapshot matches  -> PASS
      - Saved snapshot drifted  -> FAIL (exit 1) listing each drifted reference
"""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from kicad_runtime import kicad_cli

ROOT = Path(__file__).resolve().parent.parent
KICAD_CLI = kicad_cli()
PCB = ROOT / "PCIe_to_M2.kicad_pcb"
SAVED_CPL = ROOT / "bom" / "jlc_preview_current" / "PCIe_to_M2_current_jlc_cpl_preview.csv"
SNAPSHOT_JSON = ROOT / "bom" / "jlc_preview_current" / "PCIe_to_M2_current_local_bom_cpl_check.json"
CPL_DRIFT_REFS = ("CSS1", "U1", "L1", "J2", "CIN1", "CBOOT1", "CCOMP1", "RCOMP1")
# The tracked JLC-facing CPL includes this verified server model correction;
# raw KiCad placement remains separately captured in the front export.
CPL_ROTATION_OVERRIDES = {"U1": "270.000000"}
SNAPSHOT_FILE_MAP = {
    "PCIe_to_M2_current_jlc_bom_preview.csv": ROOT / "bom" / "jlc_preview_current" / "PCIe_to_M2_current_jlc_bom_preview.csv",
    "PCIe_to_M2_current_jlc_cpl_preview.csv": ROOT / "bom" / "jlc_preview_current" / "PCIe_to_M2_current_jlc_cpl_preview.csv",
    "PCIe_to_M2_current_front_cpl_raw.csv": ROOT / "bom" / "jlc_preview_current" / "PCIe_to_M2_current_front_cpl_raw.csv",
}


def _git_history_exists() -> bool:
    """True if the repo has commit history (i.e. not a first-init working copy)."""
    result = subprocess.run(
        ["git", "-C", str(ROOT), "rev-list", "--max-count=1", "HEAD"],
        capture_output=True, text=True,
    )
    return result.returncode == 0 and result.stdout.strip() != ""


def _check_snapshot_hashes() -> list[str]:
    """Verify SHA256 hashes in the snapshot JSON match the current files.

    Returns a list of drift descriptions (empty = all fresh).
    """
    if not SNAPSHOT_JSON.exists():
        return []  # No snapshot JSON — nothing to verify (first-init baseline)
    with SNAPSHOT_JSON.open(encoding="utf-8") as fh:
        snap = json.load(fh)

    drift: list[str] = []

    # Root-level pcb_sha256 and schematic_sha256
    for field, fpath in (
        ("pcb_sha256", ROOT / "PCIe_to_M2.kicad_pcb"),
        ("schematic_sha256", ROOT / "PCIe_to_M2.kicad_sch"),
    ):
        expected = snap.get(field)
        if expected is None:
            continue
        actual = hashlib.sha256(fpath.read_bytes()).hexdigest()
        if actual != expected:
            drift.append(f"{fpath.name}: snapshot {expected[:12]}… != actual {actual[:12]}…")

    # Per-file hashes in snap["files"]
    for name, fpath in SNAPSHOT_FILE_MAP.items():
        expected = snap.get("files", {}).get(name)
        if expected is None or not fpath.exists():
            continue
        actual = hashlib.sha256(fpath.read_bytes()).hexdigest()
        if actual != expected:
            drift.append(f"{name}: snapshot {expected[:12]}… != actual {actual[:12]}…")

    return drift


def main() -> int:
    # Phase 1: hash freshness (catch stale snapshot that slipped through)
    hash_drift = _check_snapshot_hashes()
    if hash_drift:
        print(
            "FAIL: snapshot hash drift (snapshot was generated from a different "
            "PCB/schematic/CSV; regenerate with tools/generate_jlc_bom_cpl.py):\n  "
            + "\n  ".join(hash_drift)
        )
        return 1

    # Phase 2: CPL coordinate drift (original gate logic)
    if not SAVED_CPL.exists():
        if _git_history_exists():
            print(
                "FAIL: tracked BOM/CPL preview snapshot is missing "
                "(restore it with `git checkout HEAD -- bom/jlc_preview_current/` "
                "or regenerate with tools/generate_jlc_bom_cpl.py)"
            )
            return 1
        print("PASS: no saved BOM/CPL preview snapshot yet (first-init baseline; pipeline will create one)")
        return 0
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
            drift.append(f"{ref}: saved=({sx},{sy},{sl},{sr}) fresh=({fx},{fy},Top,{fr})")
    if drift:
        print(
            "FAIL: stale BOM/CPL preview snapshot (regenerate with "
            "tools/generate_jlc_bom_cpl.py before ordering):\n  "
            + "\n  ".join(drift)
        )
        return 1
    print(f"PASS: BOM/CPL preview snapshot fresh for {len(CPL_DRIFT_REFS)} drift refs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
