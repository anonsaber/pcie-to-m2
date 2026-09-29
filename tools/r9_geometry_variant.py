#!/usr/bin/env python3
"""
R9-① 几何方案试验器：用同一套插入逻辑生成"另一种几何"的候选板，供 DRC 对比。

不写主工作板，只写 /tmp/lead.kicad_pcb。用于回答"lead 指定的 x=26.200 / w=2.0 /
y_top=24.000 到底能不能过 DRC"这个具体问题——用违规列表说话，而不是用推断。

用法：
  python3 tools/r9_geometry_variant.py                      # lead 几何，写 /tmp/lead.kicad_pcb
  python3 tools/r9_geometry_variant.py 25.10 22.95 1.60 ...  # 自定义
"""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.normpath(os.path.join(HERE, "..", "PCIe_to_M2.kicad_pcb"))

# --- lead 指定的几何（消息 01a0eacd，逐字）----------------------------------
X_T     = float(sys.argv[1]) if len(sys.argv) > 1 else 26.200
Y_TOP   = float(sys.argv[2]) if len(sys.argv) > 2 else 24.000
TRUNK_W = float(sys.argv[3]) if len(sys.argv) > 3 else 2.00
STUB_W  = float(sys.argv[4]) if len(sys.argv) > 4 else 0.60
OUT     = sys.argv[5] if len(sys.argv) > 5 else "/tmp/lead.kicad_pcb"

Y_BOT, X_SPINE = 1.500, 31.500
VIA_SIZE, VIA_DRILL = 0.6, 0.3
LAY_TOP, LAY_BOT, LAY_TRUNK = "F.Cu", "B.Cu", "In1.Cu"
BOTTOM_RAIL = (17.05, 1.5, 31.5, 1.5, 0.8)
SPINE       = (31.5, 1.5, 31.5, 23.0, 0.8)
INSERT_ANCHOR = "\t(embedded_fonts no)\n)\n"
SEG_RE = re.compile(
    r'\t\(segment\n'
    r'\t\t\(start ([\d.]+) ([\d.]+)\)\n'
    r'\t\t\(end ([\d.]+) ([\d.]+)\)\n'
    r'\t\t\(width ([\d.]+)\)\n'
    r'\t\t\(layer "([^"]+)"\)\n'
    r'\t\t\(net "([^"]+)"\)'
)
VIA_RE = re.compile(
    r'\t\(via\n'
    r'\t\t\(at ([\d.]+) ([\d.]+)\)\n'
    r'\t\t\(size ([\d.]+)\)\n'
    r'\t\t\(drill ([\d.]+)\)\n'
    r'\t\t\(layers "([^"]+)" "([^"]+)"\)\n'
    r'\t\t\(net "([^"]+)"\)'
)


def f(n):
    s = ("%.6f" % float(n)).rstrip("0").rstrip(".")
    return s if s else "0"


def seg_block(x0, y0, x1, y1, w, layer, net, uid):
    return ("\t(segment\n\t\t(start %s %s)\n\t\t(end %s %s)\n"
            "\t\t(width %s)\n\t\t(layer \"%s\")\n\t\t(net \"%s\")\n"
            "\t\t(uuid \"%s\")\n\t)\n"
            % (f(x0), f(y0), f(x1), f(y1), f(w), layer, net, uid))


def via_block(x, y, size, drill, top, bot, net, uid):
    return ("\t(via\n\t\t(at %s %s)\n\t\t(size %s)\n\t\t(drill %s)\n"
            "\t\t(layers \"%s\" \"%s\")\n\t\t(net \"%s\")\n"
            "\t\t(uuid \"%s\")\n\t)\n"
            % (f(x), f(y), f(size), f(drill), top, bot, net, uid))


def die(m):
    print("  ABORT: " + m)
    sys.exit(1)


txt = open(BOARD, encoding="utf-8").read()

# 网络名从板上读，不猜
net = None
for x0, y0, x1, y1, w, lay, n in SEG_RE.findall(txt):
    if {(float(x0), float(y0)), (float(x1), float(y1))} == \
       {(BOTTOM_RAIL[0], BOTTOM_RAIL[1]), (BOTTOM_RAIL[2], BOTTOM_RAIL[3])} \
       and lay == LAY_TOP and abs(float(w) - BOTTOM_RAIL[4]) < 1e-9:
        net = n
if net != "/+3V3":
    die("底轨网络是 %r，不是 /+3V3" % net)
print("  底轨网络(从板读): %s" % net)

if not (SPINE[1] <= Y_TOP <= SPINE[3]):
    print("  !! 警告: stub y=%s 不在既有 F.Cu 主干 y[%s,%s] 之内 -> 顶短接悬空"
          % (f(Y_TOP), f(SPINE[1]), f(SPINE[3])))

pos = txt.rfind(INSERT_ANCHOR)
if pos < 0:
    die("找不到插入锚点")

import uuid
blocks = [
    via_block(X_T, Y_BOT, VIA_SIZE, VIA_DRILL, LAY_TOP, LAY_BOT, net,
              str(uuid.uuid4())),
    seg_block(X_T, Y_BOT, X_T, Y_TOP, TRUNK_W, LAY_TRUNK, net, str(uuid.uuid4())),
    via_block(X_T, Y_TOP, VIA_SIZE, VIA_DRILL, LAY_TOP, LAY_BOT, net,
              str(uuid.uuid4())),
    seg_block(X_T, Y_TOP, X_SPINE, Y_TOP, STUB_W, LAY_TOP, net, str(uuid.uuid4())),
]
if Y_TOP > SPINE[3]:          # 顶短接高于既有主干顶端 -> 需要第 5 段接回主干顶端
    blocks.append(seg_block(X_SPINE, Y_TOP, X_SPINE, SPINE[3], STUB_W, LAY_TOP, net,
                            str(uuid.uuid4())))
    print("  + 第 5 段 F.Cu 竖向 (%s,%s)->(%s,%s) w=%s 接回主干顶端"
          % (f(X_SPINE), f(Y_TOP), f(X_SPINE), f(SPINE[3]), f(STUB_W)))
open(OUT, "w", encoding="utf-8").write(txt[:pos] + "".join(blocks) + txt[pos:])

print("  候选板已写: %s" % OUT)
print("  几何: viaA(%s,%s)  trunk->(%s,%s) w=%s In1.Cu  viaB(%s,%s)"
      "  stub->(%s,%s) w=%s F.Cu" % (f(X_T), f(Y_BOT), f(X_T), f(Y_TOP),
                                     f(TRUNK_W), f(X_T), f(Y_TOP),
                                     f(X_SPINE), f(Y_TOP), f(STUB_W)))
print("  铜区 x[%s, %s]" % (f(X_T - TRUNK_W / 2), f(X_T + TRUNK_W / 2)))
