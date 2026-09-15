#!/usr/bin/env python3
"""Add first-pass GND return vias around PCIe layer transitions.

Idempotent: points that already carry a GND via are left alone, so the script
can be re-run over a stitched board without duplicating vias.
"""

from pathlib import Path
import argparse
import sys

KICAD_SITE = Path(
    "/Applications/KiCad/KiCad.app/Contents/Frameworks/"
    "Python.framework/Versions/3.9/lib/python3.9/site-packages"
)
sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402

from route_high_speed_pairs import restore_prepreg_dielectrics  # noqa: E402
from kicad_net_names import find_net, net_of


STITCH_POINTS_MM = (
    # J2-side paired transitions.
    (17.50, 10.75),
    # TX/REFCLK reorder transitions.
    (35.50, 11.80),
    (39.50, 14.80),
    (43.50, 17.80),
    # J1-side transition corridor. These sit outside the paired signal vias.
    (61.30, 29.10),
    (67.80, 31.50),
    (80.20, 29.70),
    # RX (PER0-3) layer-transition return paths.  The B.Cu fans of the four RX
    # pairs start at (36.000,31.300)/(35.276,30.300) ... (30.000,26.800)/
    # (29.574,25.800); before these vias existed the nearest GND via was
    # (23.600,24.000), i.e. 6.239-14.389 mm away.  Each point below keeps a
    # >=0.20 mm modelled clearance to every non-GND item and lands within
    # 1.36 mm of both vias of its pair (TI spraar7j asks for <=5.08 mm).
    (36.338, 30.150),  # PER0_P / PER0_N
    (33.224, 30.050),  # PER1_P / PER1_N
    (31.213, 28.550),  # PER2_P / PER2_N
    (29.237, 27.050),  # PER3_P / PER3_N
    # PET2/PET3 layer-transition return paths.  After the 3313 re-route moved
    # the PET pairs to the outer layers their transition vias sat 6.946-9.547 mm
    # from the nearest GND via.  Each point below keeps a >=0.20 mm modelled
    # clearance to every non-GND item and lands within 3.92 mm of both vias of
    # its pair (TI spraar7j asks for <=5.08 mm):
    #   PET2_P (20.200,17.150) / PET2_N (19.000,17.850) -> 2.897 / 3.916 mm
    #   PET3_P (77.100,21.900) / PET3_N (77.650,20.500) -> 1.484 / 1.358 mm
    (22.900, 18.200),  # PET2_P / PET2_N
    (76.300, 20.650),  # PET3_P / PET3_N
)

VIA_DIAMETER_MM = 0.60
VIA_DRILL_MM = 0.30


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    gnd = find_net(board, "GND")
    if gnd is None:
        raise RuntimeError("Missing GND net")

    existing = []
    for track in board.GetTracks():
        if track.GetClass() != "PCB_VIA" or net_of(track) != "GND":
            continue
        pos = track.GetPosition()
        existing.append((pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)))

    added = 0
    for x_mm, y_mm in STITCH_POINTS_MM:
        # The script is re-run against already-stitched boards, so never stack a
        # second via on a point that already carries one.
        if any(abs(x_mm - x) < 0.05 and abs(y_mm - y) < 0.05 for x, y in existing):
            continue
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(
            pcbnew.VECTOR2I(pcbnew.FromMM(x_mm), pcbnew.FromMM(y_mm))
        )
        via.SetWidth(pcbnew.FromMM(VIA_DIAMETER_MM))
        via.SetDrill(pcbnew.FromMM(VIA_DRILL_MM))
        via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        via.SetNet(gnd)
        board.Add(via)
        existing.append((x_mm, y_mm))
        added += 1
    print(f"added {added} GND stitching via(s)")

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)
    # SaveBoard rewrites the stackup and can pollute the pre-preg dielectric
    # fields; restore the intended 3313 values afterwards.
    restore_prepreg_dielectrics(args.output.resolve())


if __name__ == "__main__":
    main()
