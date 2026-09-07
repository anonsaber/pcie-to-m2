#!/usr/bin/env python3
"""Create and verify the minimal KiCad project archive for EasyEDA Pro import."""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
import zipfile
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROJECT_FILES = (
    Path("PCIe_to_M2.kicad_pro"),
    Path("PCIe_to_M2.kicad_sch"),
    Path("PCIe_to_M2.kicad_pcb"),
    Path("fp-lib-table"),
)
LIBRARY_URI_RE = re.compile(r'\$\{KIPRJMOD\}/(libraries/[^"\s)]+\.pretty)')


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def package_files() -> list[Path]:
    missing = [path for path in PROJECT_FILES if not (ROOT / path).is_file()]
    if missing:
        raise RuntimeError(f"Missing required project files: {', '.join(map(str, missing))}")

    table = (ROOT / "fp-lib-table").read_text(encoding="utf-8")
    library_dirs = sorted({Path(match) for match in LIBRARY_URI_RE.findall(table)})
    if not library_dirs:
        raise RuntimeError("fp-lib-table does not register any project-local footprint libraries")

    files = list(PROJECT_FILES)
    for library_dir in library_dirs:
        source_dir = ROOT / library_dir
        if not source_dir.is_dir():
            raise RuntimeError(f"Registered footprint library is missing: {library_dir}")
        footprints = sorted(source_dir.glob("*.kicad_mod"))
        if not footprints:
            raise RuntimeError(f"Registered footprint library is empty: {library_dir}")
        files.extend(path.relative_to(ROOT) for path in footprints)
    return sorted(files, key=lambda path: path.as_posix())


def write_archive(output: Path, files: list[Path]) -> None:
    if output.exists():
        raise RuntimeError(f"Refusing to overwrite existing archive: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for relative in files:
            archive.write(ROOT / relative, relative.as_posix())


def verify_archive(output: Path, expected: list[Path]) -> None:
    expected_names = [path.as_posix() for path in expected]
    with zipfile.ZipFile(output) as archive:
        actual_names = sorted(info.filename for info in archive.infolist() if not info.is_dir())
        if actual_names != expected_names:
            raise RuntimeError("Archive file list does not match the approved import manifest")
        bad_member = archive.testzip()
        if bad_member:
            raise RuntimeError(f"Archive CRC check failed: {bad_member}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", default=date.today().isoformat(), help="date used in output name")
    parser.add_argument("--tag", help="optional identifier; defaults to current Git commit")
    args = parser.parse_args()

    check = subprocess.run(
        [sys.executable, str(ROOT / "tools/verify_export_ready.py")],
        cwd=ROOT,
        check=False,
    )
    if check.returncode:
        print("Packaging stopped because the export-readiness check failed.", file=sys.stderr)
        return check.returncode

    tag = args.tag
    if not tag:
        tag = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True
        ).strip()
    if not re.fullmatch(r"[A-Za-z0-9._-]+", tag):
        raise RuntimeError("Tag may contain only letters, numbers, dot, underscore, and hyphen")

    files = package_files()
    output = ROOT / "outputs/lceda" / f"PCIe_to_M2_KiCad_Project_{args.date}_{tag}.zip"
    write_archive(output, files)
    verify_archive(output, files)

    print(f"archive: {output}")
    print(f"files:   {len(files)}")
    print(f"bytes:   {output.stat().st_size}")
    print(f"sha256:  {sha256(output)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
