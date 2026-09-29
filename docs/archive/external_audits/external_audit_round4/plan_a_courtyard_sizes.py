#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""预案 A 辅助（只读）：为 26 个缺 courtyard 的封装算出「建议 F.CrtYd 外框尺寸」。

口径：取该封装在**封装局部坐标系**下的焊盘外包矩形，四边各外扩 0.25 mm，
      取 0.05 mm 网格取整（与板内既有 J2 courtyard 的 0.05 mm 线宽一致）。
      这只是**建议值**，实际尺寸须在封装编辑器里按器件本体/装配余量复核。
只读：仅解析 .kicad_pcb 文本。
"""
import os
import re

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
PCB = os.path.join(REPO, "PCIe_to_M2.kicad_pcb")


def sub_blocks(text, name):
    out = []
    for m in re.finditer(r"\(%s\s" % name, text):
        i = m.start()
        depth = 0
        j = i
        ins = False
        while j < len(text):
            c = text[j]
            if ins:
                if c == '"' and text[j - 1] != "\\":
                    ins = False
            elif c == '"':
                ins = True
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        out.append(text[i:j + 1])
    return out


def main():
    t = open(PCB, encoding="utf-8").read()
    fps = []
    for b in sub_blocks(t, "footprint"):
        m = re.match(r'\(footprint\s+"([^"]+)"', b)
        ref = re.search(r'\(property "Reference" "([^"]+)"', b)
        if not m or not ref:
            continue
        fps.append((ref.group(1), m.group(1), b))

    print("位号      库:封装名                                  焊盘外包(mm)         建议 CrtYd 半宽×半高")
    print("-" * 110)
    for ref, lid, b in sorted(fps, key=lambda x: x[0]):
        if "F.CrtYd" in b:
            continue
        xs, ys = [], []
        for pb in sub_blocks(b, "pad"):
            at = re.search(r"\(at\s+([-\d.]+)\s+([-\d.]+)", pb)
            sz = re.search(r"\(size\s+([-\d.]+)\s+([-\d.]+)\)", pb)
            if not at or not sz:
                continue
            x, y = float(at.group(1)), float(at.group(2))
            sx, sy = float(sz.group(1)), float(sz.group(2))
            xs += [x - sx / 2, x + sx / 2]
            ys += [y - sy / 2, y + sy / 2]
        if not xs:
            print("%-9s %-44s (无 smd 焊盘，需人工量本体)" % (ref, lid))
            continue
        w = max(xs) - min(xs)
        h = max(ys) - min(ys)
        hw = round((w / 2 + 0.25) / 0.05) * 0.05
        hh = round((h / 2 + 0.25) / 0.05) * 0.05
        print("%-9s %-44s %.3f × %.3f      ±%.2f × ±%.2f（矩形 %.2f × %.2f）"
              % (ref, lid, w, h, hw, hh, hw * 2, hh * 2))
    print()
    print("注：以上为「焊盘外包 + 0.25 mm」的建议值，封装本体（丝印/F.Fab）更大者以本体为准。")
    print("    J2 的既有 courtyard 为 fp_line 矩形 ±11.20 × ±4.80、线宽 0.05 mm，可作为风格参照。")


if __name__ == "__main__":
    main()
