#!/usr/bin/env python3
"""Verify the EasyEDA Pro native redraw schematic against structural, BOM, netlist, and DRC gates.

Checks performed on an isolated copy (or the target .eprj3 directly when --in-place is passed):
1. Pure single-board .eprj3 structure: exactly 1 board, 1 schematic (Schematic1), 1 page (P1), 1 PCB (PCB1).
2. Fresh headless reopen via LcedaRunner (waitForReady + waitForAllDocsConsistent).
3. Component count == 25 (19 BOM parts + official 69-pad J2 + native L1, J1, H3-H5; duplicate H6/H7 removed in favor of official J2 built-in locating slots).
4. Pin-to-net parity == 182/182 (reference-pins.csv excluding H6/H7 + J2:76 -> GND) with 0 mismatches.
5. Key BOM invariants: L1=C3002649, J2=C601195 (CONN-SMD_91302-32-067RDM), REN1 Name='={Value}',
   non-BOM mechanical/edge items (J1, H3-H5) marked Add into BOM='no'.
6. Native EasyEDA Pro schematic DRC == 0 errors and 0 warnings.
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from lceda_verify import LcedaRunner, VERIFY_JS  # noqa: E402

DEFAULT_EPRJ3 = (
    ROOT / "experiments/native-redraw/prototype/PCIe M2 Native Redraw Experiment.eprj3"
)
DEFAULT_REF_CSV = ROOT / "docs/assets/native-redraw/reference-pins.csv"

VERIFY_SCH_JS = (
    VERIFY_JS.split("const pcbTab =")[0]
    + "return { net: await eda.sch_Netlist.getNetlist('JLCEDA'), drc: schDrc };"
)


def check_structure(eprj3_path: Path) -> list[str]:
    errors: list[str] = []
    if not eprj3_path.exists():
        return [f"Missing project file: {eprj3_path}"]

    proj = json.loads(eprj3_path.read_text(encoding="utf-8"))
    profile = proj.get("profile", {})
    boards = list(profile.get("boards", {}).values())
    schs = list(profile.get("schematics", {}).values())
    pcbs = list(profile.get("pcbs", {}).values())

    if len(boards) != 1:
        errors.append(f"Expected 1 board, found {len(boards)}")
    if [s.get("name") for s in schs] != ["Schematic1"]:
        errors.append(f"Expected schematics ['Schematic1'], found {[s.get('name') for s in schs]}")
    if [p.get("title") for p in pcbs] != ["PCB1"]:
        errors.append(f"Expected pcbs ['PCB1'], found {[p.get('title') for p in pcbs]}")

    proj_dir = eprj3_path.parent
    if (proj_dir / "sch/Schematic2").exists():
        errors.append("Orphan directory sch/Schematic2 exists")
    if (proj_dir / "pcb/PCB1_1.epcb2").exists():
        errors.append("Orphan file pcb/PCB1_1.epcb2 exists")
    return errors


def load_reference(ref_csv: Path) -> dict[str, dict[str, str]]:
    ref: dict[str, dict[str, str]] = {}
    with ref_csv.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            # Owner decision (follow JLC official): duplicate standalone H6/H7 removed in favor of J2 (C601195) built-in locating slots.
            if row["Designator"] in ("H6", "H7"):
                continue
            ref.setdefault(row["Designator"], {})[row["Pin"]] = row["Net"]
    # Owner-approved official 69-pad J2 (C601195) adds symmetric GND hold-down tabs numbered 76.
    ref.setdefault("J2", {})["76"] = "GND"
    return ref


def check_bom_invariants(net_obj: dict) -> list[str]:
    errors: list[str] = []
    by_des: dict[str, dict] = {}
    for comp in net_obj.get("components", {}).values():
        props = comp.get("props", {})
        des = props.get("Designator")
        if des:
            by_des[des] = props

    def expect(des: str, key: str, wanted: str) -> None:
        if des not in by_des:
            errors.append(f"Missing component {des}")
            return
        got = by_des[des].get(key)
        if got != wanted:
            errors.append(f"{des}.{key} expected {wanted!r}, got {got!r}")

    expect("L1", "Supplier Part", "C3002649")
    expect("L1", "Add into BOM", "yes")
    expect("L1", "Name", "={Value}")
    expect("J2", "Supplier Part", "C601195")
    expect("J2", "FootprintName", "CONN-SMD_91302-32-067RDM")
    expect("J2", "Add into BOM", "yes")
    expect("REN1", "Name", "={Value}")
    expect("REN1", "Supplier Part", "C25803")
    for non_bom in ("J1", "H3", "H4", "H5"):
        expect(non_bom, "Add into BOM", "no")
    return errors


def check_netlist_parity(net_obj: dict, ref_pin_nets: dict[str, dict[str, str]]) -> tuple[int, int, list[tuple]]:
    total_ref = sum(len(pm) for pm in ref_pin_nets.values())
    matched = 0
    mismatches: list[tuple] = []
    seen_pins = 0

    for comp in net_obj.get("components", {}).values():
        des = comp.get("props", {}).get("Designator")
        for pinfo in comp.get("pinInfoMap", {}).values():
            pnum = str(pinfo.get("number", ""))
            got = pinfo.get("net", "")
            want = ref_pin_nets.get(des, {}).get(pnum, "")
            seen_pins += 1
            if got == want:
                matched += 1
            else:
                mismatches.append((des, pnum, got, want))

    if seen_pins != total_ref:
        mismatches.append(("__TOTAL__", str(seen_pins), f"seen={seen_pins}", f"expected={total_ref}"))
    return matched, total_ref, mismatches


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Verify EasyEDA Pro native redraw schematic.")
    ap.add_argument("--project", type=Path, default=DEFAULT_EPRJ3, help="Path to .eprj3 file")
    ap.add_argument("--ref-csv", type=Path, default=DEFAULT_REF_CSV, help="Path to reference-pins.csv")
    ap.add_argument("--in-place", action="store_true", help="Open target directly instead of an isolated temp copy")
    ap.add_argument("--json-out", type=Path, default=None, help="Optional path to write verification summary JSON")
    ap.add_argument("--timeout", type=int, default=180, help="Headless CLI timeout in seconds")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    eprj3 = args.project.resolve()
    ref_csv = args.ref_csv.resolve()

    struct_errors = check_structure(eprj3)
    ref_pin_nets = load_reference(ref_csv)

    tmpdir_obj = None
    target = eprj3
    try:
        if not args.in_place:
            tmpdir_obj = tempfile.TemporaryDirectory(prefix="verify_native_sch_")
            copied = Path(tmpdir_obj.name) / eprj3.parent.name
            shutil.copytree(eprj3.parent, copied)
            target = copied / eprj3.name

        with LcedaRunner() as runner:
            runner.open_headless(target)
            res = runner.invoke(VERIFY_SCH_JS, timeout=args.timeout)
    finally:
        if tmpdir_obj is not None:
            tmpdir_obj.cleanup()

    net_obj = json.loads(res["net"])
    drc_items = res.get("drc") or []

    comp_count = len(net_obj.get("components", {}))
    matched, total_ref, mismatches = check_netlist_parity(net_obj, ref_pin_nets)
    bom_errors = check_bom_invariants(net_obj)
    drc_counts = dict(Counter(item.get("rule", "UNKNOWN") for item in drc_items))

    all_ok = (
        not struct_errors
        and comp_count == 25
        and matched == total_ref
        and not mismatches
        and not bom_errors
        and len(drc_items) == 0
    )

    summary = {
        "ok": all_ok,
        "project": str(eprj3),
        "structure_errors": struct_errors,
        "components": comp_count,
        "expected_components": 25,
        "pin_matched": matched,
        "pin_total": total_ref,
        "mismatches": mismatches[:20],
        "bom_errors": bom_errors,
        "drc_total": len(drc_items),
        "drc_by_rule": drc_counts,
    }
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Structure errors: {len(struct_errors)} {struct_errors if struct_errors else ''}".strip())
    print(f"Components in netlist: {comp_count}/25")
    print(f"Pin-to-net parity: matched={matched}/{total_ref}, mismatches={len(mismatches)}")
    if mismatches:
        print("  Sample mismatches:", mismatches[:10])
    print(f"BOM invariants: {len(bom_errors)} errors {bom_errors if bom_errors else ''}".strip())
    print(f"Native schematic DRC: {len(drc_items)} items -> {drc_counts}")
    if drc_items:
        for item in drc_items[:10]:
            print("  DRC:", item.get("type"), item.get("rule"), [x.get("name") for x in item.get("primitives", [])][:6])
    print("RESULT:", "PASS" if all_ok else "FAIL")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
