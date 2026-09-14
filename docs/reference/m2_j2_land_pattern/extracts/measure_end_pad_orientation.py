#!/usr/bin/env python3
"""端固定焊盘方向量线（证据复现脚本）。
用途：对原厂图纸（栅格图）做像素量线，判定 J2 端固定焊盘矩形的长边方向。

标定：图内触点在图上是 11px 宽 x 60px 高的竖条，步进 19px。
      已知触点 0.30mm(沿长轴) x 1.55mm(沿宽轴)、pitch 0.50mm(每排)
      => 比例 = 19px / 0.50mm = 38.0 px/mm

用法： python3 measure_end_pad_orientation.py /tmp/umax-2.png
"""
import sys
from PIL import Image

def runs(px, W, H, x0, x1, y0, y1, minlen, axis):
    out = []
    if axis == 'h':
        for y in range(y0, y1):
            s = None
            for x in range(x0, x1 + 1):
                v = (x < x1) and (px[x, y] < 128)
                if v and s is None:
                    s = x
                if (not v) and s is not None:
                    if x - s >= minlen:
                        out.append(('h', y, s, x - 1, x - s))
                    s = None
    else:
        for x in range(x0, x1):
            s = None
            for y in range(y0, y1 + 1):
                v = (y < y1) and (px[x, y] < 128)
                if v and s is None:
                    s = y
                if (not v) and s is not None:
                    if y - s >= minlen:
                        out.append(('v', x, s, y - 1, y - s))
                    s = None
    return out

def main(path):
    im = Image.open(path).convert('L')
    px = im.load(); W, H = im.size
    PPM = 38.0  # px/mm, 由触点 pitch 标定
    print("image", W, "x", H, "scale=%.1f px/mm" % PPM)
    # 端固定焊盘候选区（左右端）：以 4 条边配成闭合矩形
    for (x0, x1, tag) in [(430, 510, 'left'), (1215, 1295, 'right')]:
        hs = [r for r in runs(px, W, H, x0, x1, 380, 500, 35, 'h')]
        vs = [r for r in runs(px, W, H, x0, x1, 380, 500, 35, 'v')]
        top = [r for r in hs if r[1] <= 390]      # y
        bot = [r for r in hs if r[1] >= 480]
        mid = (x0 + x1) / 2.0
        lef = [r for r in vs if r[4] >= 95 and r[1] < mid]   # 竖边长>=95px 的才是矩形边
        rig = [r for r in vs if r[4] >= 95 and r[1] >= mid]
        if not (top and bot and lef and rig):
            print(tag, "no rectangle  hs=%s vs=%s" % (hs, vs)); continue
        yt, yb = top[0][1], bot[0][1]
        xl, xr = lef[0][1], rig[0][1]
        wpx, hpx = xr - xl, yb - yt
        print("%s端矩形: x %d..%d (%dpx, 长轴方向)  y %d..%d (%dpx, 宽轴方向)  => 长轴方向 %.2f mm x 宽轴方向 %.2f mm"
              % (tag, xl, xr, wpx, yt, yb, hpx, wpx / PPM, hpx / PPM))
    print("若为 1.20(沿长轴x) x 2.75(沿宽轴y) => 与原厂推荐布局一致；")
    print("若为 2.75(沿长轴x) x 1.20(沿宽轴y) => 与本工程封装一致。")

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '/tmp/umax-2.png')
