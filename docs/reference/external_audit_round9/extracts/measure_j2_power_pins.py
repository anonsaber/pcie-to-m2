#!/usr/bin/env python3
"""R9-② step 1: extract J2 footprint pad geometry + net assignment (read-only).

Usage:
    PCIE_M2_KICAD_PYTHON=1 python3 measure_j2_power_pins.py

Output: every J2 pad (number, net, global position, copper size, layers),
then the +3V3 pin subset.
"""
import pcbnew

BOARD = "/home/okabe/Repo/pcie-to-m2/PCIe_to_M2.kicad_pcb"
board = pcbnew.LoadBoard(BOARD)

fp = [f for f in board.GetFootprints() if f.GetReference() == "J2"][0]
pos = fp.GetPosition()
print(f"J2 footprint: {fp.GetFPIDAsString()}")
print(f"  footprint origin: ({pos.x / 1e6:.4f}, {pos.y / 1e6:.4f})")
print()
print(f"{'pad':>4}  {'net':<14} {'gx':>9} {'gy':>9} {'shape':<7} {'W mm':>7} {'L mm':>7} {'drill':>7}  layers")

rows = []
it = fp.Pads().begin()
try:
    pad = it.value()
except StopIteration:
    pad = None
while pad is not None:
    n = pad.GetNumber()
    g = pad.GetPosition()
    sh = pad.GetShape()
    size = pad.GetSize()
    w, h = float(size.x) / 1e6, float(size.y) / 1e6
    try:
        drill = float(pad.GetDrillX()) / 1e6
    except Exception:
        drill = 0.0
    layers = [
        pcbnew.LayerName(l)
        for l in (pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu,
                  pcbnew.F_Mask, pcbnew.B_Mask, pcbnew.F_Paste, pcbnew.B_Paste,
                  pcbnew.F_SilkS, pcbnew.B_SilkS)
        if pad.IsOnLayer(l)
    ]
    rows.append((int(n), n, pad.GetNetname(), float(g.x) / 1e6, float(g.y) / 1e6, w, h, drill, ",".join(layers)))
    try:
        pad = it.next()
    except StopIteration:
        pad = None

rows.sort()
for num, n, net, gx, gy, w, h, drill, layers in rows:
    print(f"{n:>4}  {net:<14} {gx:>9.4f} {gy:>9.4f} {sh:<7} {w:>7.4f} {h:>7.4f} {drill:>7.3f}  {layers}")

print()
p3v3 = [r for r in rows if "+3V3" in r[2]]
print(f"+3V3 pins on J2: count = {len(p3v3)}")
for num, n, net, gx, gy, w, h, drill, layers in p3v3:
    print(f"  pad {n:<3} ({gx:.4f}, {gy:.4f})  {w:.4f} x {h:.4f} mm  drill={drill:.3f}  {layers}")
