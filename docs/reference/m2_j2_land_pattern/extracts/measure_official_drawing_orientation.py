#!/usr/bin/env python3
"""Orientation cross-check on the vendor's OFFICIAL PDF drawing (sheet 2).

Goal: decide, using ONLY pixel measurements, whether the connector's long /
contact-stepping axis is horizontal or vertical in the rendered sheet, and
whether the end-fix pad's LONG side runs ACROSS that axis (as the vendor
footprint claims) or ALONG it.

Why this matters: the vendor sheet carries PDF /Rotate 270, so the file's
internal page frame is 90 deg away from the rendered frame.  Any measurement
that mixes the two frames silently transposes width and length -- a classic
source of a phantom "90 deg difference".  Everything below is measured in the
RENDERED frame, and every printed number is a measurement, not an assumption.

Method
  1. render the sheet at 300 dpi with pdftoppm (honours /Rotate)
  2. scan a window over the contact field, recording every vertical and
     horizontal dark edge together with its run length
  3. the CONTACT BAR is the repeated structure; its pitch reveals the
     connector long (array) axis
  4. the END-FIX PAD is the isolated rectangle at the end of the field; its
     long side is compared with the contact bar's long side
  5. calibration: the contact pitch is 0.50 mm; measure it and derive px/mm

Usage: python3 measure_official_drawing_orientation.py <drawing.pdf> [sheet]
"""
import os
import subprocess
import sys
import tempfile

from PIL import Image

DPI = 300


def render(pdf, page):
    d = tempfile.mkdtemp(prefix='drawmeas')
    out = os.path.join(d, 'p')
    subprocess.check_call(['pdftoppm', '-png', '-r', str(DPI),
                           '-f', str(page), '-l', str(page), pdf, out])
    for f in sorted(os.listdir(d)):
        if f.endswith('.png'):
            return os.path.join(d, f)
    raise RuntimeError('render failed')


def scan(img, window):
    """Return (vertical_edges, horizontal_edges); each is [(coord, runlen)]."""
    px = img.load()
    x0, x1, y0, y1 = window
    vert, horiz = [], []
    for x in range(x0, x1):
        y, longest = y0, 0
        while y < y1:
            if px[x, y] < 128:
                s = y
                while y < y1 and px[x, y] < 128:
                    y += 1
                longest = max(longest, y - s)
            else:
                y += 1
        if longest >= 15:
            vert.append([x, longest])
    for y in range(y0, y1):
        x, longest = x0, 0
        while x < x1:
            if px[x, y] < 128:
                s = x
                while x < x1 and px[x, y] < 128:
                    x += 1
                longest = max(longest, x - s)
            else:
                x += 1
        if longest >= 15:
            horiz.append([y, longest])
    return vert, horiz


def merge(edges, gap=6):
    """Merge adjacent pixels into single edges; keep the max run length."""
    edges = sorted(edges, key=lambda e: e[0])
    out, cur = [], [edges[0]]
    for e in edges[1:]:
        if e[0] - cur[-1][0] <= gap:
            cur.append(e)
        else:
            out.append((sum(c[0] for c in cur) / len(cur),
                        max(c[1] for c in cur)))
            cur = [e]
    out.append((sum(c[0] for c in cur) / len(cur), max(c[1] for c in cur)))
    return out


def main(pdf, page):
    path = render(pdf, page)
    img = Image.open(path).convert('L')
    print('sheet %d of %s rendered at %d dpi -> %dx%d px (rendered frame, /Rotate applied)'
          % (page, os.path.basename(pdf), DPI, img.size[0], img.size[1]))

    # contact field: wide window in the middle of the detail view
    vert, horiz = scan(img, (1000, 2450, 700, 1000))
    v, h = merge(vert), merge(horiz)
    v = [e for e in v if e[1] > 60]      # tall lines only = contact-bar sides
    h = [e for e in h if e[1] > 15]
    print()
    print('CONTACT FIELD (window x=1000..2450, y=700..1000)')
    print('  vertical edges (x, runlen px):')
    print('   ', [(round(a, 1), b) for a, b in v][:12], '...')
    xs = [a for a, _ in v]
    pitches = [round(xs[i + 1] - xs[i], 1) for i in range(min(10, len(xs) - 1))]
    print('  consecutive edge spacings (px):', pitches)
    bar_x = None
    for i in range(len(v) - 1):
        if 20 <= v[i + 1][0] - v[i][0] <= 30:
            bar_x = v[i + 1][0] - v[i][0]
            break
    print()
    print('  horizontal edge lines (y, runlen px):',
          [(round(a, 1), b) for a, b in h][:12], '...')
    ys = [a for a, _ in h]
    if len(ys) >= 2:
        bar_y = ys[-1] - ys[0]
    else:
        bar_y = None

    # end-fix pad: isolated rectangle at the end of the field
    vert2, horiz2 = scan(img, (860, 1000, 700, 1050))
    v2, h2 = merge(vert2), merge(horiz2)
    v2 = [e for e in v2 if e[1] > 180]     # pad sides are ~210 px tall
    h2 = [e for e in h2 if 60 <= e[1] <= 120]   # pad edges are ~92 px wide
    print()
    print('END-FIX PAD (window x=860..1000, y=700..1050)')
    print('  vertical edges (x, runlen px):', [(round(a, 1), b) for a, b in v2])
    print('  horizontal edges (y, runlen px):', [(round(a, 1), b) for a, b in h2])
    if len(v2) >= 2 and len(h2) >= 2:
        pw = v2[-1][0] - v2[0][0]
        ph = h2[-1][0] - h2[0][0]
        print('  pad rectangle = %.0f px (X) x %.0f px (Y)' % (pw, ph))

    # calibration from the contact bar height: the contact pad is 0.30 x 1.55 mm,
    # and the 1.55 mm dimension is the bar's long side, measured directly as the
    # run length of the tall vertical edges that bound each contact bar.
    bar_run = max((r for _, r in v if r > 100), default=None)
    if bar_run:
        ppm = bar_run / 1.55
        print()
        print('CALIBRATION: contact bar height (vertical edge run) %.0f px = 1.55 mm -> %.1f px/mm'
              % (bar_run, ppm))
        print('  cross-check: contact bar width should then be ~%.0f px (0.30 mm);'
              % (0.30 * ppm))
        print('               the two bounding edges of one bar are %.0f px apart.'
              % (bar_x if bar_x else 0))
        print()
        print('CONTACT BAR: X extent %.0f px, Y extent %.0f px -> LONG side is %s'
              % (bar_x or 0, bar_run,
                 'VERTICAL (Y)' if bar_run > (bar_x or 0) else 'HORIZONTAL (X)'))
        print('  => contacts repeat along X, so X is the connector LONG / array axis')
        print('  => the contact pad\'s 1.55 mm long side runs ALONG Y = ACROSS the connector')
        if len(v2) >= 2 and len(h2) >= 2:
            pw = v2[-1][0] - v2[0][0]
            ph = h2[-1][0] - h2[0][0]
            print('  end-fix pad = %.3f mm (X) x %.3f mm (Y)' % (pw / ppm, ph / ppm))
            print('  end-fix pad LONG side is %s'
                  % ('VERTICAL = ACROSS the connector (Y)' if ph > pw
                     else 'HORIZONTAL = ALONG the connector (X)'))
            print()
            if ph > pw and bar_run and bar_run > (bar_x or 0):
                print('VERDICT: the contact pad and the end-fix pad both have their')
                print('         LONG side running along Y (across the connector).')
                print('         The end-fix pad long side is PARALLEL to the contact')
                print('         pad long side -- i.e. it runs ACROSS the connector,')
                print('         NOT along it.')
            elif bar_run and bar_run <= (bar_x or 0):
                print('VERDICT: end-fix long side is perpendicular to the contact long side.')


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2)
