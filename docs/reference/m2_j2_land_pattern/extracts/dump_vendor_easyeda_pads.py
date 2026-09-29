#!/usr/bin/env python3
"""Frame-invariant re-verification of the J2 end-fix pad orientation.

Reads the vendor's own MACHINE-READABLE footprint (LCSC/EasyEDA C601195
package, as shipped in datasheets/easyeda/C601195.bettereasy.json) and
reports, in that footprint's own coordinate frame:

  * every contact pad size + centre  -> lets us DERIVE which axis is the
    connector long (array / contact-stepping) axis and which is the wide axis
  * the end-fix pad (designator 76) size + centre

Because both the contact pads and the end-fix pad are expressed in the SAME
frame, the comparison "is the end-fix pad's long side parallel or
perpendicular to the contact pad's long side" is invariant to how the
footprint is later placed or rotated on a board.  The same comparison is then
run on our own KiCad footprint (see measure_footprint_end_pad_layers.py and
the companion note), so no manual coordinate transforms are involved.

Usage: python3 dump_vendor_easyeda_pads.py [path/to/C601195.bettereasy.json]
"""
import json
import sys


def mil(v):
    if isinstance(v, str):
        return float(v.replace('mil', ''))
    return float(v)


def main(path):
    d = json.load(open(path))
    head = d['packageDetail']['dataStr']['head']
    pkg = d['packageDetail']
    print('source file :', path)
    print('doc name    :', json.load(open(path)).get('name') or head.get('name'))
    print('package     :', pkg.get('title'))
    print('units       : PAD width/height/centre are "mil" strings (1 mil = 0.0254 mm)')
    print()

    pads = [s for s in pkg['dataStr']['shape'] if s.get('type') == 'PAD']
    contacts = [s for s in pads if str(s['number']) != '76']
    fixes = [s for s in pads if str(s['number']) == '76']

    print('--- contact pads (n=%d) ---' % len(contacts))
    sizes = sorted({(mil(s['width']), mil(s['height'])) for s in contacts})
    print('distinct contact sizes (mil):', sizes)
    for w, h in sizes:
        print('  %.4f x %.4f mil  =  %.4f x %.4f mm'
              % (w, h, w * 0.0254, h * 0.0254))
    xs = [mil(s['center']['x']) for s in contacts]
    ys = [mil(s['center']['y']) for s in contacts]
    print('contact X span = %.4f mil (%.4f mm)' % (max(xs) - min(xs), (max(xs) - min(xs)) * 0.0254))
    print('contact Y span = %.4f mil (%.4f mm)' % (max(ys) - min(ys), (max(ys) - min(ys)) * 0.0254))
    print('distinct Y rows (mil):', sorted(set(ys)))
    print('=> contacts STEP along X  => X = connector LONG / array axis')
    print('=> two rows separated along Y => Y = WIDE axis')
    print()

    print('--- end-fix pads (designator 76, n=%d) ---' % len(fixes))
    for s in fixes:
        w, h = mil(s['width']), mil(s['height'])
        pts = s['points']
        dx = max(p['x'] for p in pts) - min(p['x'] for p in pts)
        dy = max(p['y'] for p in pts) - min(p['y'] for p in pts)
        print('  centre=%s %s  w=%s h=%s  rotation=%s  layer=%s'
              % (s['center']['x'], s['center']['y'], s['width'], s['height'],
                 s['rotation'], s.get('layer') or s.get('layermask')))
        print('     -> %.4f mm ALONG long/array axis (X)  x  %.4f mm ALONG wide axis (Y)'
              % (w * 0.0254, h * 0.0254))
        print('     -> bbox from points: dx=%.4f dy=%.4f (canvas units, 10 units = 1 mil)'
              % (dx, dy))
    print()


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1
         else 'datasheets/easyeda/C601195.bettereasy.json')
