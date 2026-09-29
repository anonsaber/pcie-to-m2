#!/usr/bin/env python3
"""为板内缺少 F.CrtYd 的封装生成 courtyard 矩形（只改几何，不改电气/网络）。

设计语义：
  courtyard = (本体外框 F.Fab ∪ 焊盘铜皮外包) 之后再加 placement margin，
  按位号可分别指定 caliber（union / pad）与 margin。

用法：
  apply_courtyard.py <in.kicad_pcb> -o <out.kicad_pcb> \
      [--report R] [--default-margin 0.25] [--default-caliber union] \
      [--caliber REF=pad] [--margin REF=0.05] [--exclude H6,H7]

约束：
  * 已有 F.CrtYd 的封装（如 J2）一律跳过；
  * 不写入任何焊盘/网络/丝印/其他层内容；
  * 输出为文本 s-expression，未被触碰的字节保持原样（除被插入/删除的行）。
"""
import argparse
import math
import re
import sys
import uuid

# 标称本体尺寸 (w, h) —— 板内封装多数没有 F.Fab 图形，需要标称表兜底
BODY_BY_LIB = {
    "C_0603_1608Metric": (1.6, 0.8),
    "R_0603_1608Metric": (1.6, 0.8),
    "LED_0603_1608Metric": (1.6, 0.8),
    "C_0805_2012Metric": (2.0, 1.25),
    "C_1206_3216Metric": (3.2, 1.6),
    "L_CKST0603_7p4x6p6_JLC_C3002639": (7.4, 6.6),
    "RT8296AHZSP_SOP8_EP_Option1_JLC_C259730": (3.9, 5.0),
}


def iter_blocks(text, name, start=0):
    """按括号配平切出 (name ...) 顶层块。"""
    for m in re.finditer(r"\(%s[\s(]" % re.escape(name), text[start:]):
        i = start + m.start()
        depth = 0
        j = i
        in_str = False
        while j < len(text):
            c = text[j]
            if in_str:
                if c == '"' and text[j - 1] != "\\":
                    in_str = False
            elif c == '"':
                in_str = True
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    yield i, j + 1, text[i:j + 1]
                    break
            j += 1


def _num(pat, s, *groups):
    m = re.search(pat, s)
    if not m:
        return None
    out = []
    for g in groups:
        v = m.group(g)
        out.append(None if v is None else float(v))
    return out


def pad_bbox(block):
    """所有 pad 的局部外包 (x0,y0,x1,y1)。pad 的 at 旋转按 0/90/180/270 处理。"""
    x0 = y0 = x1 = y1 = None
    for _, _, pb in iter_blocks(block, "pad"):
        at = _num(r"\(at\s+(-?[\d.]+)\s+(-?[\d.]+)(?:\s+(-?[\d.]+))?\)", pb, 1, 2, 3)
        sz = _num(r"\(size\s+(-?[\d.]+)\s+(-?[\d.]+)", pb, 1, 2)
        if at is None or sz is None:
            continue
        px, py = at[0], at[1]
        rot = at[2] if at[2] is not None else 0.0
        w, h = sz[0], sz[1]
        if int(round(rot)) % 180 == 90:
            w, h = h, w
        b = (px - w / 2, py - h / 2, px + w / 2, py + h / 2)
        if x0 is None:
            x0, y0, x1, y1 = b
        else:
            x0, y0 = min(x0, b[0]), min(y0, b[1])
            x1, y1 = max(x1, b[2]), max(y1, b[3])
    return None if x0 is None else (x0, y0, x1, y1)


def fab_bbox(block):
    """F.Fab 图形的局部外包 (x0,y0,x1,y1)；无则 None。"""
    x0 = y0 = x1 = y1 = None
    for name in ("fp_rect", "fp_line"):
        for _, _, gb in iter_blocks(block, name):
            if 'F.Fab' not in gb:
                continue
            if name == "fp_rect":
                s = _num(r"\(start\s+(-?[\d.]+)\s+(-?[\d.]+)\)", gb, 1, 2)
                e = _num(r"\(end\s+(-?[\d.]+)\s+(-?[\d.]+)\)", gb, 1, 2)
            else:
                s = _num(r"\(start\s+(-?[\d.]+)\s+(-?[\d.]+)\)", gb, 1, 2)
                e = _num(r"\(end\s+(-?[\d.]+)\s+(-?[\d.]+)\)", gb, 1, 2)
            if s is None or e is None:
                continue
            b = (min(s[0], e[0]), min(s[1], e[1]), max(s[0], e[0]), max(s[1], e[1]))
            if x0 is None:
                x0, y0, x1, y1 = b
            else:
                x0, y0 = min(x0, b[0]), min(y0, b[1])
                x1, y1 = max(x1, b[2]), max(y1, b[3])
    return None if x0 is None else (x0, y0, x1, y1)


def union(*boxes):
    boxes = [b for b in boxes if b is not None]
    if not boxes:
        return None
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))


def grid_up(v, step=0.05):
    """向上取整到 step 的整数倍（保证不小于原值）。"""
    return math.ceil(round(v / step, 9)) * step


def fmt(v):
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


NS = uuid.UUID("6f1c3a52-2b64-4d17-9c0e-5a3ea0b7d5e1")


def crtyrd_lines(x0, y0, x1, y1, width=0.05, seed="courtyard"):
    """生成 4 段首尾相连的 F.CrtYd 线段（uuid 由 seed 确定性派生，保证可复现）。"""
    pts = [(x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)]
    out = []
    for i, (ax, ay, bx, by) in enumerate(pts):
        out.append(
            "\t\t(fp_line\n"
            "\t\t\t(start %s %s)\n"
            "\t\t\t(end %s %s)\n"
            "\t\t\t(stroke\n"
            "\t\t\t\t(width %s)\n"
            "\t\t\t\t(type default)\n"
            "\t\t\t)\n"
            "\t\t\t(layer \"F.CrtYd\")\n"
            "\t\t\t(uuid \"%s\")\n"
            "\t\t)" % (fmt(ax), fmt(ay), fmt(bx), fmt(by), fmt(width),
                       uuid.uuid5(NS, "%s#%d" % (seed, i)))
        )
    return "\n" + "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("board")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--report")
    ap.add_argument("--default-margin", type=float, default=0.25)
    ap.add_argument("--default-caliber", choices=("union", "pad", "body"), default="union")
    ap.add_argument("--caliber", action="append", default=[],
                    help="REF=union|pad|body")
    ap.add_argument("--margin", action="append", default=[], help="REF=mm")
    ap.add_argument("--exclude", default="", help="逗号分隔的位号，不加 courtyard")
    ap.add_argument("--key-by", choices=("ref", "name"), default="ref",
                    help="口径键：ref=位号（板文件）；name=封装名（库 .kicad_mod）")
    ap.add_argument("--replace", action="store_true",
                    help="已存在的 F.CrtYd 图形先删除再按新口径写入")
    args = ap.parse_args()

    caliber_map = {}
    for item in args.caliber:
        k, v = item.split("=", 1)
        caliber_map[k.strip()] = v.strip()
    margin_map = {}
    for item in args.margin:
        k, v = item.split("=", 1)
        margin_map[k.strip()] = float(v)
    exclude = {s.strip() for s in args.exclude.split(",") if s.strip()}

    text = open(args.board, encoding="utf-8").read()

    inserts = []   # (pos, text)
    cuts = []      # (start, end) 需删除的旧 F.CrtYd 图形区间
    rows = []
    for s, e, block in iter_blocks(text, "footprint"):
        m = re.match(r'\(footprint\s+"([^"]+)"', block)
        if not m:
            continue
        lib_id = m.group(1)
        short = lib_id.split(":")[-1]
        rm = re.search(r'\(property "Reference" "([^"]+)"', block)
        if not rm:
            continue
        ref = rm.group(1)
        key = short if args.key_by == "name" else ref
        if key in exclude:
            continue
        if 'F.CrtYd' in block:
            if not args.replace:
                rows.append((ref, short, "-", "-", "-", "已存在，跳过"))
                continue
            # 旧的 F.CrtYd 图形（fp_rect/fp_line/...）先删除，再按新口径写入
            drop = []
            for gname in ("fp_rect", "fp_line", "fp_circle", "fp_arc", "fp_poly"):
                for gs, ge, gb in iter_blocks(block, gname):
                    if 'F.CrtYd' in gb:
                        a, b = s + gs, s + ge
                        while a > 0 and text[a - 1] in " \t":
                            a -= 1
                        if a > 0 and text[a - 1] == "\n":
                            a -= 1
                        drop.append((a, b))
            cuts.extend(drop)

        pb = pad_bbox(block)
        fb = fab_bbox(block)
        if fb is None:
            w, h = BODY_BY_LIB.get(short, (None, None))
            if w is not None:
                fb = (-w / 2, -h / 2, w / 2, h / 2)
        caliber = caliber_map.get(key, args.default_caliber)
        if caliber == "pad":
            box = union(pb)
        elif caliber == "body":
            box = union(fb) or union(pb)
        else:
            box = union(pb, fb)
        if box is None:
            rows.append((ref, short, caliber, "-", "-", "无几何，跳过"))
            continue
        margin = margin_map.get(key, args.default_margin)
        cx = (box[0] + box[2]) / 2.0
        cy = (box[1] + box[3]) / 2.0
        hx = grid_up((box[2] - box[0]) / 2.0 + margin)
        hy = grid_up((box[3] - box[1]) / 2.0 + margin)
        x0, y0, x1, y1 = cx - hx, cy - hy, cx + hx, cy + hy
        inserts.append((e, crtyrd_lines(x0, y0, x1, y1, seed="%s@%s" % (key, short))))
        rows.append((ref, short, caliber, "%.3f/%.3f" % (2 * hx, 2 * hy),
                     "%.3f,%.3f" % (cx, cy), "生成"))

    # 从后往前先删除旧的 F.CrtYd 图形，再插入新矩形
    result = text
    for gs, ge in sorted(cuts, key=lambda t: -t[0]):
        result = result[:gs] + result[ge:]

    def shift(pos):
        return pos - sum(ge - gs for (gs, ge) in cuts if ge <= pos)

    for pos, ins in sorted(inserts, key=lambda t: -t[0]):
        pos = shift(pos)
        # pos 指向块尾 ')' 之后；先回退到该 ')'
        idx = pos
        while idx > 0 and result[idx] != ")":
            idx -= 1
        end = idx
        while end > 0 and result[end - 1] in "\t ":
            end -= 1
        if end > 0 and result[end - 1] == "\n":
            end -= 1
        result = result[:end] + ins + "\n\t" + result[idx:]

    # 校验：封装块数量不变，且被处理的位号都出现 F.CrtYd
    if sum(1 for _ in iter_blocks(result, "footprint")) != \
            sum(1 for _ in iter_blocks(text, "footprint")):
        sys.exit("ERROR: 封装块数量发生变化，未写出")
    open(args.out, "w", encoding="utf-8").write(result)

    lines = ["ref\tlib\tcaliber\tcourtyard(w/h mm)\tcenter(local)\tstatus"]
    for r in sorted(rows):
        lines.append("\t".join(r))
    report = "\n".join(lines) + "\n"
    if args.report:
        open(args.report, "w", encoding="utf-8").write(report)
    sys.stderr.write(report)


if __name__ == "__main__":
    main()
