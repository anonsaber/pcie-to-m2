"""Compare a native Route A ZIP and current sources with reviewed evidence."""

import argparse
import hashlib
import json
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path
from zipfile import BadZipFile, ZipFile

try:
    from review_panel_geometry import GerberFile, measure
except ImportError as exc:
    sys.exit(f"NOT_AVAILABLE: {exc}. See docs/production/DFM_REVIEW.md")

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "docs/production/route_a_review.json"
BOM = "bom/jlc_preview_current/PCIe_to_M2_current_jlc_"
SOURCES = (
    "PCIe_to_M2_readonly_baseline/pcb/PCIe_to_M2.epcb2",
    "PCIe_to_M2_readonly_baseline/sch/PCIe_to_M2/PCIe_to_M2.esch2",
    BOM + "bom_preview.csv",
    BOM + "cpl_preview.csv",
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def normalized(value):
    # Keep all artwork coordinates to six decimal places in mm. Aperture
    # IDs and unused tool definitions vary between native exports.
    if isinstance(value, float):
        return round(value, 6) or 0.0
    if isinstance(value, (tuple, list)):
        return [normalized(v) for v in value]
    if isinstance(value, dict):
        return {k: normalized(v) for k, v in value.items()}
    return value


def artwork(path):
    digest = hashlib.sha256()
    for obj in GerberFile.open(path).objects:
        if str(obj.unit) != "mm":
            raise ValueError(f"Unexpected units in {path.name}")
        for primitive in obj.to_primitives():
            record = [type(primitive).__name__, normalized(asdict(primitive))]
            digest.update(json.dumps(record, sort_keys=True, allow_nan=False).encode() + b"\n")
    return digest.hexdigest()


def collect(archive, root):
    fingerprints = {name: sha((ROOT / name).read_bytes()) for name in SOURCES}
    with ZipFile(archive) as z:
        for item in z.infolist():
            name = item.filename
            if name == "FlyingProbeTesting.json" or (name.startswith("PCB") and name.endswith(".txt")):
                continue
            if not name.startswith(("Gerber_", "Drill_")):
                raise ValueError(f"Unexpected ZIP member: {name}")
            if "/" in name or "\\" in name or name in fingerprints:
                raise ValueError(f"Unexpected or duplicate artwork path: {name}")
            path = root / name
            path.write_bytes(z.read(item))
            if name.endswith(".DRL"):
                lines = [line for line in path.read_bytes().splitlines()
                         if not line.startswith(b";EasyEDA Pro Client ")]
                fingerprints[name] = sha(b"\n".join(lines))
            else:
                fingerprints[name] = artwork(path)
    return fingerprints


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path)
    parser.add_argument("--candidate", action="store_true", help="Print hashes for review, never update the baseline")
    args = parser.parse_args()
    print("ZIP SHA-256", sha(args.zip.read_bytes()))
    with tempfile.TemporaryDirectory() as folder:
        actual = collect(args.zip, Path(folder))
        if args.candidate:
            print(json.dumps(actual, indent=2, sort_keys=True))
        expected = json.loads(BASELINE.read_text())
        changed = sorted(k for k in actual.keys() | expected.keys() if actual.get(k) != expected.get(k))
        for key in changed:
            print("REVIEW REQUIRED:", key)
        measure(Path(folder), check=True)
    if changed:
        return 1
    print("PASS: reviewed source, BOM/CPL, artwork and drill fingerprints match. CAM approval remains separate.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, BadZipFile, ValueError, KeyError, StopIteration) as exc:
        sys.exit(f"FAIL: preview check: {exc}")
