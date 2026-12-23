#!/usr/bin/env python3
"""Verify the EasyEDA Pro PCB against the reviewed PCIe/M.2 pin map."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eprj3_parser import (
    LAYER_BOTTOM,
    LAYER_TOP,
    MIL_TO_MM,
    parse_log_documents,
    pcb_components,
    pcb_pad_nets,
)

BOARD = Path("PCIe_to_M2_native/pcb/PCB1.epcb2")
LEGACY_BOARD = Path("unsupport-legacy/PCIe_to_M2_readonly_baseline/pcb/PCIe_to_M2.epcb2")
DESIGN = Path("docs/design/DESIGN.md")

J1_NETS = {
    "A1": "PRSNT#", "A2": "+12V", "A3": "+12V", "A4": "GND",
    "A11": "PERST#",
    "A12": "GND", "A13": "REFCLK_P", "A14": "REFCLK_N", "A15": "GND",
    "A16": "PER0_P", "A17": "PER0_N", "A18": "GND", "A20": "GND",
    "A21": "PER1_P", "A22": "PER1_N", "A23": "GND", "A24": "GND",
    "A25": "PER2_P", "A26": "PER2_N", "A27": "GND", "A28": "GND",
    "A29": "PER3_P", "A30": "PER3_N", "A31": "GND",
    "B1": "+12V", "B2": "+12V", "B3": "+12V", "B4": "GND",
    "B7": "GND",
    "B11": "PEWAKE#", "B13": "GND", "B14": "PET0_P", "B15": "PET0_N",
    "B16": "GND", "B18": "GND", "B19": "PET1_P", "B20": "PET1_N",
    "B21": "GND", "B22": "GND", "B23": "PET2_P", "B24": "PET2_N",
    "B25": "GND", "B26": "GND", "B27": "PET3_P", "B28": "PET3_N",
    "B29": "GND", "B31": "PRSNT#", "B32": "GND",
}

J2_NETS = {
    "1": "GND", "2": "+3V3", "3": "GND", "4": "+3V3",
    "5": "PER3_N", "7": "PER3_P", "9": "GND", "10": "DAS_DSS#",
    "11": "PET3_N", "12": "+3V3", "13": "PET3_P", "14": "+3V3", "15": "GND",
    "16": "+3V3", "17": "PER2_N", "18": "+3V3", "19": "PER2_P", "21": "GND",
    "23": "PET2_N", "25": "PET2_P", "27": "GND", "29": "PER1_N",
    "31": "PER1_P", "33": "GND", "35": "PET1_N", "37": "PET1_P",
    "39": "GND", "41": "PER0_N", "43": "PER0_P", "45": "GND",
    "47": "PET0_N", "49": "PET0_P", "50": "PERST#", "51": "GND",
    "52": "GND", "53": "REFCLK_N", "54": "PEWAKE#", "55": "REFCLK_P",
    "57": "GND", "69": "PEDET", "70": "+3V3", "71": "GND",
    "72": "+3V3", "73": "GND", "74": "+3V3", "75": "GND",
}

DOCUMENTED_ROWS = (
    "| PCIe Lane 0 Host TX | B14 / B15 | `PET0_P` / `PET0_N` | 49 / 47 |",
    "| PCIe Lane 0 Host RX | A16 / A17 | `PER0_P` / `PER0_N` | 43 / 41 |",
    "| PCIe Lane 1 Host TX | B19 / B20 | `PET1_P` / `PET1_N` | 37 / 35 |",
    "| PCIe Lane 1 Host RX | A21 / A22 | `PER1_P` / `PER1_N` | 31 / 29 |",
    "| PCIe Lane 2 Host TX | B23 / B24 | `PET2_P` / `PET2_N` | 25 / 23 |",
    "| PCIe Lane 2 Host RX | A25 / A26 | `PER2_P` / `PER2_N` | 19 / 17 |",
    "| PCIe Lane 3 Host TX | B27 / B28 | `PET3_P` / `PET3_N` | 13 / 11 |",
    "| PCIe Lane 3 Host RX | A29 / A30 | `PER3_P` / `PER3_N` | 7 / 5 |",
    "| Reference Clock | A13 / A14 | `REFCLK_P` / `REFCLK_N` | 55 / 53 |",
)


def check_nets(reference: str, comp_id: str, pad_nets: dict[tuple[str, str], str], valid_nums: set[str], expected: dict[str, str], findings: list[str]) -> None:
    actual = {num: pad_nets[(comp_id, num)] for num in valid_nums if pad_nets.get((comp_id, num))}
    if actual != expected:
        for num in sorted(set(actual) | set(expected)):
            if actual.get(num) != expected.get(num):
                findings.append(
                    f"{reference}.{num}: expected {expected.get(num, '<unconnected>')}, "
                    f"found {actual.get(num, '<unconnected>')}"
                )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("board", nargs="?", type=Path, default=None, help="Path to .epcb2 board file (default: native PCB1.epcb2)")
    ap.add_argument("--legacy", action="store_true", help="Audit unmaintained legacy baseline (unsupport-legacy/)")
    ap.add_argument(
        "--allow-j2-pin76-gnd",
        action="store_true",
        help="Explicitly authorize official J2 footprint dual pin-76 GND hold-down tabs",
    )
    args = ap.parse_args(argv)
    board_path = args.board if args.board is not None else (LEGACY_BOARD if args.legacy else BOARD)
    docs = parse_log_documents(board_path.resolve())
    pcb = next(d for d in docs if d.doc_type == "PCB")
    fps = {d.uuid: d for d in docs if d.doc_type == "FOOTPRINT"}
    comps = pcb_components(pcb)
    pad_nets = pcb_pad_nets(pcb)
    findings: list[str] = []

    if "J1" not in comps or "J2" not in comps:
        raise SystemExit("J1 or J2 is missing")

    j1, j2 = comps["J1"], comps["J2"]
    j1_fp = fps[j1["attrs"]["Footprint"]]
    j2_fp = fps[j2["attrs"]["Footprint"]]

    j1_pads = {str(b.get("num", "")): b for _, b in j1_fp.iter_type("PAD") if b.get("num")}
    j2_pads = {str(b.get("num", "")): b for _, b in j2_fp.iter_type("PAD") if b.get("num")}

    expected_j2 = dict(J2_NETS)
    if args.allow_j2_pin76_gnd:
        expected_j2["76"] = "GND"

    check_nets("J1", j1["id"], pad_nets, set(j1_pads), J1_NETS, findings)
    check_nets("J2", j2["id"], pad_nets, set(j2_pads), expected_j2, findings)

    j1_rot = float(j1["comp"].get("angle") or 0.0)
    if not math.isclose(j1_rot, 0.0, abs_tol=0.001):
        findings.append(f"J1 rotation is {j1_rot:.3f} deg")

    for number, pad in j1_pads.items():
        expected_layer = LAYER_BOTTOM if number.startswith("A") else LAYER_TOP
        if pad.get("layerId") != expected_layer:
            findings.append(f"J1.{number} layerId is {pad.get('layerId')}, expected {expected_layer}")
        dp = pad.get("defaultPad", {})
        w = float(dp["width"]) * MIL_TO_MM
        h = float(dp["height"]) * MIL_TO_MM
        expected_height = 3.2 if number in {"A1", "B31"} else 4.3
        if not math.isclose(w, 0.7, abs_tol=0.001) or not math.isclose(h, expected_height, abs_tol=0.001):
            findings.append(f"J1.{number} size is {w:.3f} x {h:.3f} mm, expected 0.700 x {expected_height:.3f} mm")
        mask_key = "bottomSolderExpansion" if expected_layer == LAYER_BOTTOM else "topSolderExpansion"
        if pad.get(mask_key) == -1000:
            findings.append(f"J1.{number} solder mask opening is suppressed ({mask_key}=-1000)")

    design_text = DESIGN.read_text(encoding="utf-8")
    for row in DOCUMENTED_ROWS:
        if row not in design_text:
            findings.append(f"DESIGN.md is missing canonical pin-map row: {row}")

    print("# External PCIe/M.2 Pin-Map Audit\n")
    print(f"Board: `{board_path}`")
    print(f"Design map: `{DESIGN}`\n")
    if findings:
        print(f"Result: **FAIL** ({len(findings)} findings)\n")
        for f in findings:
            print(f"- {f}")
        return 1
    active = ["--allow-j2-pin76-gnd"] if args.allow_j2_pin76_gnd else []
    print(f"Active design exceptions: {active or 'none'}")
    print(
        "Result: **PASS**. J1/J2 connected pad assignments match the reviewed external "
        "pin map; J1 A-side pads are on Bottom, B-side pads are on Top, active finger "
        "sizes match, and DESIGN.md carries all nine high-speed mappings."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
