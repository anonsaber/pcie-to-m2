"""Negative controls on a temporary copy of a reviewed native Route A ZIP."""

import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def expect(script, path, code, marker):
    result = subprocess.run([sys.executable, str(ROOT / "tools" / script), str(path)],
                            cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode != code or marker not in result.stdout:
        raise RuntimeError(f"Unexpected result for {path}: {result.stdout}")
    print(f"OK {path.name}: {marker}")


def main(archive):
    check = "check_route_a_preview.py"
    expect(check, archive, 0, "PASS: reviewed")
    with tempfile.TemporaryDirectory() as tmp, ZipFile(archive) as source:
        for name, member, before, after, marker in [
            ("mask", "Gerber_TopLayer.GTL", b"Y-2536000D01", b"Y-2522000D01", "DACT1 clearance below"),
            ("hole", "Drill_NPTH_Through.DRL", b"X26.85Y-24.0", b"X26.86Y-24.0", "NPTH flash mismatch"),
            ("missing", "Gerber_TopPasteMaskLayer.GTP", None, None, "REVIEW REQUIRED: Gerber_TopPasteMaskLayer.GTP"),
            ("spoke", "Gerber_BottomLayer.GBL", b"X6165000Y-3189746D01", b"X6165000Y-3250000D01", "A12 historic tie"),
        ]:
            changed = Path(tmp) / (name + ".zip")
            with ZipFile(changed, "w") as z:
                for item in source.namelist():
                    data = source.read(item)
                    if item == member:
                        if before is None:
                            continue
                        if before not in data:
                            raise ValueError(f"Fixture no longer matches {member}")
                        data = data.replace(before, after)
                    z.writestr(item, data)
            expect(check, changed, 1, marker)

        pcb = ROOT / "PCIe_to_M2_readonly_baseline/pcb/PCIe_to_M2.epcb2"
        changed = Path(tmp) / pcb.name
        changed.write_bytes(pcb.read_bytes().replace(b"-998.4252", b"-992.9134"))
        expect("audit_jlc_dfm_constraints.py", changed, 1, "DACT1 td_0025 differs")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
