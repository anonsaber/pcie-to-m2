#!/usr/bin/env python3
"""R9-② step 2: how does the internal /+3V3 net reach the 9 J2 power pads?

Read-only. Reports:
  - every trace segment on /+3V3 (layer, width, endpoints)
  - every copper zone: net, layer, and whether any J2 +3V3 pad falls inside it
  - per pad: the nearest same-net copper contact (trace endpoint or zone) and
    the gap between pad edge and that contact
"""
import pcbnew

BOARD = "/home/okabe/Repo/pcie-to-m2/PCIe_to_M2.kicad_pcb"
board = pcbnew.LoadBoard(BOARD)

fp = [f for f in board.GetFootprints() if f.GetReference() == "J2"][0]
p3v3_pads = []
it = fp.Pads().begin()
try:
    pad = it.value()
except StopIteration:
    pad = None
while pad is not None:
    if "+3V3" in pad.GetNetname():
        p3v3_pads.append(pad)
    try:
        pad = it.next()
    except StopIteration:
        pad = None

print(f"J2 +3V3 pads: {len(p3v3_pads)}")
print()
print("=== TRACE SEGMENTS on /+3V3 ===")
print(f"{'layer':<8} {'w mm':>7}  (x1,y1) -> (x2,y2)          length mm")
n_tr = 0
for tr in board.GetTracks():
    if "+3V3" in (tr.GetNetname() or ""):
        p1, p2 = tr.GetStart(), tr.GetEnd()
        L = ((p2.x - p1.x) ** 2 + (p2.y - p1.y) ** 2) ** 0.5 / 1e6
        print(f"{tr.GetLayerName():<8} {tr.GetWidth()/1e6:>7.4f}  ({p1.x/1e6:8.4f},{p1.y/1e6:8.4f}) "
              f"-> ({p2.x/1e6:8.4f},{p2.y/1e6:8.4f})   {L:8.4f}")
        n_tr += 1
print(f"total trace segments: {n_tr}")

print()
print("=== VIAS on /+3V3 ===")
n_vi = 0
for vi in board.GetVertices():
    if "+3V3" in (vi.GetNetname() or ""):
        g = vi.GetPosition()
        try:
            d = float(vi.GetDrillX()) / 1e6
        except Exception:
            d = 0.0
        print(f"  via at ({g.x/1e6:8.4f},{g.y/1e6:8.4f})  drill={d:.3f}  layers={vi.GetLayerName()}")
        n_vi += 1
print(f"total vias: {n_vi}")

print()
print("=== COPPER ZONES ===")
print(f"{'net':<12} {'layer':<8} {'polygon?':<10}  pad-corners-inside")
zones = board.GetCopperZones()
zlist = list(zones)
print(f"total zones: {len(zlist)}")
for z in zlist:
    net = z.GetNetname()
    print(f"  net={net!r:<24} layer={pcbnew.LayerName(z.GetLayer()):<8} "
          f"zone_type={'ZONE_FILL' if z.GetzoneFill() else '?'}")
