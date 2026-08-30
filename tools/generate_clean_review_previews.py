#!/usr/bin/env python3
"""Generate centered, annotation-light SVGs for layout discussion."""

from pathlib import Path
import argparse
import re
import subprocess

KICAD_CLI = Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")


def export_svg(board, output, layers, mirror=False):
    command = [
        str(KICAD_CLI),
        "pcb",
        "export",
        "svg",
        "--mode-single",
        "--page-size-mode",
        "2",
        "--exclude-drawing-sheet",
        "--fit-page-to-board",
        "--layers",
        layers,
        "--output",
        str(output),
    ]
    if mirror:
        command.append("--mirror")
    command.append(str(board))
    subprocess.run(command, check=True)


def make_browser_friendly(path):
    content = path.read_text()
    content = re.sub(
        r'width="[^"]+" height="[^"]+" viewBox=',
        'width="100%" height="100%" preserveAspectRatio="xMidYMid meet" viewBox=',
        content,
        count=1,
    )
    path.write_text(content)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("board", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--prefix", default="FORMAL_DRC_CLEAN")
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    front = args.output_dir / f"{args.prefix}_front.svg"
    back = args.output_dir / f"{args.prefix}_back.svg"

    export_svg(
        args.board,
        front,
        "F.Cu,F.Silkscreen,User.Drawings,Edge.Cuts",
    )
    export_svg(args.board, back, "B.Cu,B.Silkscreen,Edge.Cuts", mirror=True)

    # KiCad's default User.Drawings color is too light on a white review page.
    front.write_text(front.read_text().replace("#C2C2C2", "#334155"))
    make_browser_friendly(front)
    make_browser_friendly(back)


if __name__ == "__main__":
    main()
