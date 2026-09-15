#!/usr/bin/env python3
"""Report formal PCIe pair copper lengths, P/N skew, and via counts."""

from pathlib import Path
import argparse
import os
import sys

KICAD_ROOT = Path("/Applications/KiCad/KiCad.app/Contents")
KICAD_PYTHON = KICAD_ROOT / "Frameworks/Python.framework/Versions/3.9/bin/python3.9"
KICAD_SITE = KICAD_ROOT / "Frameworks/Python.framework/Versions/3.9/lib/python3.9/site-packages"
if os.environ.get("PCIE_M2_KICAD_PYTHON") != "1":
    if not KICAD_PYTHON.exists():
        raise SystemExit(
            "KiCad Python not found. Run this audit on a machine with KiCad installed: "
            f"{KICAD_PYTHON}"
        )
    env = dict(os.environ, PCIE_M2_KICAD_PYTHON="1")
    os.execve(str(KICAD_PYTHON), [str(KICAD_PYTHON), *sys.argv], env)
sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402
from kicad_net_names import find_net, net_of


PAIRS = (
    "REFCLK",
    "PET0",
    "PET1",
    "PET2",
    "PET3",
    "PER0",
    "PER1",
    "PER2",
    "PER3",
)


def net_metrics(board, net_name):
    copper_length = 0.0
    via_count = 0
    for item in board.Tracks():
        if net_of(item) != net_name:
            continue
        if isinstance(item, pcbnew.PCB_VIA):
            via_count += 1
        else:
            copper_length += pcbnew.ToMM(item.GetLength())
    return copper_length, via_count


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pcb", nargs="?", type=Path, default=Path("PCIe_to_M2.kicad_pcb"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.pcb.resolve()))
    rows = []
    for pair in PAIRS:
        p_length, p_vias = net_metrics(board, f"{pair}_P")
        n_length, n_vias = net_metrics(board, f"{pair}_N")
        rows.append(
            (pair, p_length, n_length, abs(p_length - n_length), p_vias, n_vias)
        )

    lines = [
        "# Formal High-Speed Length Audit",
        "",
        f"Board: `{args.pcb.name}`",
        "",
        "Copper length excludes vertical distance through vias; via count is reported separately.",
        "",
        "| Pair | P length (mm) | N length (mm) | P/N skew (mm) | Vias P/N |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    lines.extend(
        f"| {pair} | {p_length:.6f} | {n_length:.6f} | {skew:.6f} | {p_vias} / {n_vias} |"
        for pair, p_length, n_length, skew, p_vias, n_vias in rows
    )
    lines.extend(
        [
            "",
            f"Maximum measured intra-pair copper skew: `{max(row[3] for row in rows):.6f} mm`.",
        ]
    )
    report = "\n".join(lines) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report)
    print(report, end="")


if __name__ == "__main__":
    main()
