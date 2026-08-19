#!/usr/bin/env python3
"""Remove the two optional board mounting holes while retaining M.2 retention."""

from pathlib import Path
import argparse
import sys

KICAD_SITE = Path(
    "/Applications/KiCad/KiCad.app/Contents/Frameworks/"
    "Python.framework/Versions/3.9/lib/python3.9/site-packages"
)
sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    removed = set()
    for footprint in list(board.GetFootprints()):
        reference = footprint.GetReference()
        if reference in {"H1", "H2"}:
            board.Delete(footprint)
            removed.add(reference)

    if removed != {"H1", "H2"}:
        raise RuntimeError(f"Expected H1/H2, removed: {sorted(removed)}")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)


if __name__ == "__main__":
    main()
