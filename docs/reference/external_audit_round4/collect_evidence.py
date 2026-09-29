#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第四轮外部审核 · 原始抽取采集器（只读，v2：纯文本 s-expression 解析）

产出 extracts/pads_board_vs_official_lib_2026-09-15.txt 的原始内容。

为什么用纯文本解析而不用 pcbnew：
  lib_footprint_mismatch 比较的是封装在文件中的序列化内容（封装局部坐标系）。
  pcbnew 的 GetFPRelativePosition() 会受封装朝向影响、FootprintLoad() 又会重排 UUID，
  两条路都容易引入口径偏差。这里直接解析 .kicad_pcb / .kicad_mod 的文本，
  按「封装局部坐标」逐条比对焊盘，与 DRC 的口径一致。

只读保证：仅读取文件文本；不写任何设计文件。

用法：
  cd <repo>
  PCIE_M2_KICAD_PYTHON=1 python3 docs/reference/external_audit_round4/collect_evidence.py \
      > docs/reference/external_audit_round4/extracts/pads_board_vs_official_lib_2026-09-15.txt
"""
import os
import glob
import re

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
PCB = os.path.join(REPO, "PCIe_to_M2.kicad_pcb")
CUSTOM = os.path.join(REPO, "libraries", "Custom.pretty")
PROD = os.path.join(REPO, "libraries", "Production.pretty")
GLOBAL_LIBS = "/usr/share/kicad/footprints"

SEMANTIC = {
    "C1": "0603_review_C_M2_1", "C2": "0603_review_C_M2_2",
    "C3": "0603_review_C_M2_3", "C4": "0603_review_C_M2_4",
    "CBOOT1": "0603_review_CBOOT", "CCOMP1": "0603_review_CCOMP",
    "CIN1": "0603_review_CIN1", "CIN2": "0603_review_CIN2",
    "COUT1": "0603_review_COUT1", "COUT2": "0603_review_COUT2",
    "CSS1": "0603_review_CSS", "DACT1": "0603_review_D_ACT",
    "RACT1": "0603_review_R_ACT", "RCOMP1": "0603_review_RCOMP",
    "REN1": "0603_review_REN", "RFB1": "0603_review_RFB1",
    "RFB2": "0603_review_RFB2", "RPEDET1": "0603_review_R_PEDET",
}


def blocks(text):
    """切出顶层 (footprint ...) / 顶层 (pad ...) 子块（按括号配平）。"""
    out = []
    for m in re.finditer(r"\(footprint\s", text):
        i = m.start()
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
                    break
            j += 1
        out.append(text[i:j + 1])
    return out


def sub_blocks(text, name):
    out = []
    for m in re.finditer(r"\(%s\s" % name, text):
        i = m.start()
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
                    break
            j += 1
        out.append(text[i:j + 1])
    return out


def get_ref(block):
    m = re.search(r'\(property "Reference" "([^"]*)"', block)
    return m.group(1) if m else "?"


def parse_pads(block):
    """pad 号 -> dict(局部 at/size/rratio/shape/layers)"""
    out = {}
    for pb in sub_blocks(block, "pad"):
        m = re.match(r'\(pad\s+"([^"]*)"\s+(\S+)', pb)
        if not m:
            continue
        num, shape = m.group(1), m.group(2)
        at = re.search(r"\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)", pb)
        sz = re.search(r"\(size\s+([-\d.]+)\s+([-\d.]+)\)", pb)
        rr = re.search(r"\(roundrect_rratio\s+([-\d.]+)\)", pb)
        lay = re.search(r"\(layers((?:\s+\"[^\"]*\")+)\)", pb)
        out[num] = {
            "shape": shape,
            "x": float(at.group(1)) if at else None,
            "y": float(at.group(2)) if at else None,
            "rot": float(at.group(3)) if (at and at.group(3)) else 0.0,
            "sx": float(sz.group(1)) if sz else None,
            "sy": float(sz.group(2)) if sz else None,
            "rr": float(rr.group(1)) if rr else None,
            "layers": tuple(sorted(lay.group(1).split())) if lay else (),
            "uuid": (re.search(r'\(uuid\s+"([^"]+)"', pb).group(1)
                     if re.search(r'\(uuid\s+"([^"]+)"', pb) else None),
        }
    return out


def sig(pads, with_uuid=False):
    def one(p):
        v = (p["x"], p["y"], p["rot"], p["sx"], p["sy"], p["shape"], p["rr"], p["layers"])
        return (v + (p["uuid"],)) if with_uuid else v
    return tuple(sorted((n, one(p)) for n, p in pads.items()))


def fmt(pads):
    return "; ".join(
        "%s %s@(%+.3f,%+.3f,%g) %.3f×%.3f r=%s" % (
            n, p["shape"], p["x"], p["y"], p["rot"], p["sx"], p["sy"],
            ("%.2f" % p["rr"]) if p["rr"] is not None else "-")
        for n, p in sorted(pads.items())
    )


def main():
    print("# 第四轮外部审核 · 原始抽取 A：板内焊盘几何 vs 官方全局库 / 本地库")
    print("# 生成日期：2026-09-15")
    print("# 生成命令：")
    print("#   cd <repo>")
    print("#   PCIE_M2_KICAD_PYTHON=1 python3 docs/reference/external_audit_round4/collect_evidence.py \\")
    print("#       > docs/reference/external_audit_round4/extracts/pads_board_vs_official_lib_2026-09-15.txt")
    print("# 口径：直接解析 .kicad_pcb / .kicad_mod 文本，取文件中的**原始存储值**逐项比对")
    print("#       （与 DRC lib_footprint_mismatch 的告警口径最接近；最终判定以重跑 DRC 为准）；")
    print("#       坐标单位 mm。")
    print("#       比较项 = pad 号、at(x,y,rot)、size(x,y)、形状、roundrect_rratio、层集合。")
    print("# 本文件为原始抽取输出，写入后不再修改。")
    print()

    pcb_text = open(PCB, encoding="utf-8").read()
    fp_blocks = [b for b in blocks(pcb_text)
                 if not b.rstrip().endswith("(embedded_fonts no)")
                 or True]
    board = {}
    for b in fp_blocks:
        r = get_ref(b)
        if r in board or r == "?":
            continue
        board[r] = b
    board_pads = {r: parse_pads(b) for r, b in board.items()}

    # 本地库
    local = {}
    localtxt = {}
    for d in (CUSTOM, PROD):
        for f in sorted(glob.glob(os.path.join(d, "*.kicad_mod"))):
            nm = os.path.splitext(os.path.basename(f))[0]
            t = open(f, encoding="utf-8").read()
            localtxt[nm] = t
            local[nm] = parse_pads(t)

    # 官方库引用
    official = []
    for r, b in sorted(board.items()):
        m = re.search(r'\(footprint\s+"([^"]+)"', b)
        lid = m.group(1)
        if lid.split(":")[0] in ("Custom", "Production"):
            continue
        official.append((r, lid))

    print("=" * 78)
    print("## 1. 板内实例焊盘 vs 官方全局库同名封装（封装局部坐标）")
    print("=" * 78)
    print()
    print("引用官方全局库的板内实例：%d 个" % len(official))
    print()
    n_bad = 0
    for ref, lid in official:
        nick, item = lid.split(":", 1)
        lp = os.path.join(GLOBAL_LIBS, nick + ".pretty", item + ".kicad_mod")
        libp = parse_pads(open(lp, encoding="utf-8").read()) if os.path.exists(lp) else {}
        same = sig(board_pads[ref]) == sig(libp)
        if not same:
            n_bad += 1
        print("-- %-9s %s:%s" % (ref, nick, item))
        print("   板内    : %s" % fmt(board_pads[ref]))
        print("   官方库  : %s" % (fmt(libp) if libp else "(库文件不存在)"))
        print("   焊盘一致: %s" % ("是" if same else "否"))
        print()
    print("小结：%d/%d 个实例的焊盘定义与官方库同名封装不一致（含尺寸/位置/圆角比/层集合）。"
          % (n_bad, len(official)))
    print()

    print("=" * 78)
    print("## 2. 本地 libraries/Custom.pretty 副本焊盘（0603_review_* 全部文件，共 %d 个）"
          % len([k for k in local if k.startswith("0603_review_")]))
    print("=" * 78)
    print()
    for k in sorted(k for k in local if k.startswith("0603_review_")):
        print("-- %-22s : %s" % (k, fmt(local[k])))
    print()

    print("=" * 78)
    print("## 3. 焊盘 UUID 溯源（板内焊盘 UUID 是否逐字出现在本地库文件原始文本中）")
    print("=" * 78)
    print()
    print("说明：由封装文件里的 (uuid ...) 逐字匹配。板内实例的每个焊盘 UUID 都只在")
    print("      一个本地库文件中出现，从而可直接指认该实例的来源副本。")
    print()
    n_hit = 0
    for ref, lid in official:
        uus = [p["uuid"] for p in board_pads[ref].values()]
        hits = sorted(nm for nm, t in localtxt.items() if all(u and u in t for u in uus))
        if hits:
            n_hit += 1
        print("-- %-9s %s" % (ref, ", ".join(u or "?" for u in uus)))
        print("   来源本地库文件: %s" % (", ".join(hits) if hits else "无"))
    print()
    print("小结：%d/%d 个实例的全部焊盘 UUID 都能在本地库文件中找到。" % (n_hit, len(official)))
    print()

    print("=" * 78)
    print("## 4. 改指本地库的可行性（逐位号比对焊盘定义）")
    print("=" * 78)
    print()
    ok, need = [], []
    for ref, lid in official:
        key = sig(board_pads[ref])
        matches = sorted(k for k, p in local.items() if sig(p) == key)
        s = SEMANTIC.get(ref, "-")
        if s in local:
            rel = "与板内焊盘一致" if sig(local[s]) == key else "与板内焊盘不一致"
        else:
            rel = "无同名副本"
        (ok if matches else need).append(ref)
        print("-- %-9s %s" % (ref, lid))
        print("   板内焊盘        : %s" % fmt(board_pads[ref]))
        print("   来源本地副本    : %s（%s）" % (s, rel))
        print("   本地副本焊盘    : %s" % (fmt(local[s]) if s in local else "-"))
        print("   焊盘完全一致的本地副本: %d 个%s" % (
            len(matches), ("  -> " + ", ".join(matches)) if matches else ""))
        print("   结论            : %s" % ("可零铜层改动改指本地库" if matches
                                        else "无焊盘完全一致的本地副本，需新建/更新本地封装"))
    print()
    print("小结：")
    print("  可零铜层改动改指本地库：%d 个 -> %s" % (len(ok), ", ".join(sorted(ok))))
    print("  无焊盘一致副本、需新建/更新本地封装：%d 个 -> %s"
          % (len(need), ", ".join(sorted(need))))
    print()
    print("  注：无论改指与否，仅编辑 lib_id 一行不会改变板内已存的焊盘定义，")
    print("      故铜层零改动；本地库文件与板内定义一致是 lib_footprint_mismatch")
    print("      消失的必要条件（本包实验显示并不充分——还需本地库文件本身规范化），")
    print("      最终以重跑 DRC 的实测结果为准。")
    print()

    print("=" * 78)
    print("## 5. 计数")
    print("=" * 78)
    print()
    print("板内封装总数                                    : %d" % len(board))
    print("引用官方全局库的实例数                          : %d" % len(official))
    print("libraries/Custom.pretty 中 0603_review_* 文件数 : %d"
          % len([k for k in local if k.startswith("0603_review_")]))
    fpid_local = sum(1 for b in board.values()
                     if "0603_review_" in (re.search(r'\(footprint\s+"([^"]+)"', b).group(1)))
    print("板内 FPID 指向 0603_review_* 的实例数           : %d" % fpid_local)
    print()
    print("** End of extraction **")


if __name__ == "__main__":
    main()
