#!/usr/bin/env python3
"""V7：校验本仓自有库（Custom.pretty / Production.pretty）中，被整改的封装与板内实例一致。

比较范围：焊盘定义（号/位置/尺寸/形状/层）+ F.CrtYd 矩形几何（归一化为局部矩形，忽略 uuid）。
不比较：Reference/Value 等实例属性、uuid、其他层图形（本任务未触及）。

用法： python3 verify_courtyard_lib_equivalence.py <repo_root>
退出码：0 = 全部一致。
"""
import re
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from apply_courtyard import iter_blocks, pad_bbox  # noqa: E402

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."

# 位号 -> 本仓库文件（相对 repo 根）
TARGETS = {
    "H3": "libraries/Custom.pretty/M2_2260_standoff_GND_H3.kicad_mod",
    "H4": "libraries/Custom.pretty/M3_NPTH_3.4mm.kicad_mod",
    "H5": "libraries/Custom.pretty/M3_NPTH_3.4mm.kicad_mod",
    "J1": "libraries/Production.pretty/PCIe_x8_mech_x4_active_edge_candidate.kicad_mod",
    "U1": "libraries/Production.pretty/RT8296AHZSP_SOP8_EP_Option1_JLC_C259730.kicad_mod",
    "L1": "libraries/Production.pretty/L_CKST0603_7p4x6p6_JLC_C3002639.kicad_mod",
}


def pads_sig(text):
    sig = []
    for _, _, b in iter_blocks(text, "footprint"):
        for _, _, pb in iter_blocks(b, "pad"):
            m = re.match(r'\(pad\s+"([^"]*)"', pb) or re.match(r"\(pad\s+(\S+)", pb)
            n = m.group(1) if m else "?"
            at = re.search(r"\(at\s+(-?[\d.]+)\s+(-?[\d.]+)(?:\s+(-?[\d.]+))?\)", pb)
            sz = re.search(r"\(size\s+(-?[\d.]+)\s+(-?[\d.]+)", pb)
            sh = re.search(r"\(([a-z_]+)\s*\n?\s*\(at", pb)
            shape = re.search(r'(thru_hole|smd|connect|np_thru_hole)', pb)
            layers = []
            for _, _, lb in iter_blocks(pb, "layers"):
                layers = sorted(re.findall(r'"?([A-Za-z0-9_.]+)"?', lb))
            sig.append((n, at.group(1), at.group(2), at.group(3) or "0",
                        sz.group(1), sz.group(2), shape.group(1) if shape else "?",
                        ",".join(layers)))
    return sorted(sig)


def crtyd_rect(text):
    xs, ys = [], []
    for _, _, b in iter_blocks(text, "footprint"):
        for gn in ("fp_line", "fp_rect"):
            for _, _, gb in iter_blocks(b, gn):
                if "F.CrtYd" not in gb:
                    continue
                st = re.search(r"\(start\s+(-?[\d.]+)\s+(-?[\d.]+)\)", gb)
                en = re.search(r"\(end\s+(-?[\d.]+)\s+(-?[\d.]+)\)", gb)
                for v in (st.group(1), en.group(1)):
                    xs.append(float(v))
                for v in (st.group(2), en.group(2)):
                    ys.append(float(v))
    if not xs:
        return None
    return (min(xs), min(ys), max(xs), max(ys))


def board_footprint(text, ref):
    for _, _, b in iter_blocks(text, "footprint"):
        m = re.search(r'\(property "Reference" "([^"]+)"', b)
        if m and m.group(1) == ref:
            return b
    return None


board = open("%s/PCIe_to_M2.kicad_pcb" % ROOT, encoding="utf-8").read()
ok = True
print("ref\tlib_file\tpads\tcourtyard\tresult")
for ref, rel in TARGETS.items():
    lib = open("%s/%s" % (ROOT, rel), encoding="utf-8").read()
    bb = board_footprint(board, ref)
    if bb is None:
        print("%s\t%s\t-\t-\tFAIL(板内无此位号)" % (ref, rel))
        ok = False
        continue
    same_pads = pads_sig(bb) == pads_sig(lib)
    rb, rl = crtyd_rect(bb), crtyd_rect(lib)
    same_cr = (rb is not None and rl is not None
               and all(abs(a - b) < 1e-6 for a, b in zip(rb, rl)))
    res = "OK" if (same_pads and same_cr) else "FAIL"
    if res == "FAIL":
        ok = False
    print("%s\t%s\t%s\t%s\t%s" % (ref, rel, same_pads, same_cr, res))
    if not same_pads:
        print("   board pads:", pads_sig(bb))
        print("   lib   pads:", pads_sig(lib))
    if not same_cr:
        print("   board crtyd:", rb, " lib crtyd:", rl)
print("V7:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
