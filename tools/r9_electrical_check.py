#!/usr/bin/env python3
"""
R9-① 电学重算 —— 用参考脚本的节点法模型，对实际落地的几何算峰值单针电流。

参考模型：docs/reference/external_audit_round9/extracts/compare_remediation_variants.py
（节点法，SSD 作 0 V 参考；与 verify_per_pin_current.py 的梯形递推在 as-is 情形
  一致到 < 1e-12。）

为什么不是直接拿 `currents(feed_res_top=...)`：
  参考模型把第二条馈入路径当成"从节点 B（脊线底端 (31.5,1.5)）到
  节点 S8（脊线顶端 (31.5,23.0)）"的一条支路。本方案的分支点 M 实际落在
  底部铜轨的 (25.10,1.50)，在 SRC 与 B 之间，而不是 B 本身。直接套用会
  漏掉 M→B 那一段轨阻。这里把 TRUNK 拆成 SRC→M 与 M→B 两段，把第二条
  路径挂在 M 与 S8 之间，得到精确拓扑。

几何（全部从 .kicad_pcb 实测/按落地坐标）：
  轨    (17.05,1.5)→(31.5,1.5)   w=0.8   F.Cu  1 oz (35 um)
  分支点 M = (25.10,1.50)         -> SRC 侧 8.05 mm, B 侧 6.40 mm
  主干 In1.Cu  (25.10,1.50)→(25.10,22.85)  线宽 w, 长 21.35 mm, 0.5 oz (17.5 um)
  顶短接 F.Cu (25.10,22.85)→(31.50,22.85)  w=0.6, 长 6.40 mm, 1 oz
  via 2 个, 0.6 pad / 0.3 drill, 满高

用法：
    export PCIE_M2_KICAD_PYTHON=1
    python3 tools/r9_electrical_check.py
"""
from __future__ import annotations

import importlib.util
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(REPO, "docs/reference/external_audit_round9/extracts",
                   "compare_remediation_variants.py")

RHO = 1.68e-8
T_OUTER = 35e-6
T_INNER = 17.5e-6
I_TOTAL = 3.0
RC_TEST = 30.0e-3      # plan §2.4 采用的测试触点电阻
LIMIT = 0.5            # A, 单针上限

# --- 分支点 M 的位置：底部铜轨 (17.05,1.5) -> (31.5,1.5) ------------------
RAIL_X0, RAIL_X1 = 17.05, 31.50
X_M = 25.10
SEG_M_SRC = RAIL_X0 - RAIL_X0 + (X_M - RAIL_X0)   # 6.40 mm  (轨内 SRC 侧)
SEG_M_B = RAIL_X1 - X_M                            # 8.05 mm  (轨内 B 侧)

Y_BOT = 1.500
Y_TOP = 22.950
TRUNK_L = Y_TOP - Y_BOT    # 21.45 mm  (25.10,1.50) -> (25.10,22.95)
STUB_L = RAIL_X1 - X_M     # (25.10,22.95) -> (31.50,22.95) = 6.40 mm
STUB_W = 0.6


def R(len_mm, w_mm, t_m):
    """一段铜线的电阻，单位 ohm。"""
    return RHO * len_mm * 1e-3 / (w_mm * 1e-3 * t_m)


def load_ref():
    spec = importlib.util.spec_from_file_location("crm", REF)
    mod = importlib.util.module_from_spec(spec)
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):
        spec.loader.exec_module(mod)
    return mod


def solve(ref, r_pre, r_mb, r_feed):
    """在参考模型的节点表上插一个分支点 M。

    拓扑：
      SRC --r_pre-- M --r_mb-- B
      B -- SEG_R[0] -- S0 -- ... -- S8
      M --r_feed-- S8            (第二条馈入路径)
      S_k -- K(k, rc) -- SSD
    """
    names = ["SRC", "M", "B"] + [f"S{k}" for k in range(ref.N)] + ["SSD"]
    idx = {nd: i for i, nd in enumerate(names)}
    n = len(names)
    A = [[0.0] * n for _ in range(n)]
    b = [0.0] * n
    b[idx["SRC"]] = I_TOTAL

    def add(a, c, g):
        A[idx[a]][idx[a]] += g
        A[idx[c]][idx[c]] += g
        A[idx[a]][idx[c]] -= g
        A[idx[c]][idx[a]] -= g

    add("SRC", "M", 1.0 / r_pre)
    add("M", "B", 1.0 / r_mb)
    if r_feed > 0:
        add("M", f"S{ref.N-1}", 1.0 / r_feed)
    add("B", "S0", 1.0 / ref.SEG_R[0])
    for k in range(ref.N - 1):
        add(f"S{k}", f"S{k+1}", 1.0 / ref.SEG_R[k + 1])
    for k in range(ref.N):
        add(f"S{k}", "SSD", 1.0 / ref.K(k, RC_TEST))

    fixed = {"SSD"}
    free = [nd for nd in names if nd not in fixed]
    fi = {nd: i for i, nd in enumerate(free)}
    K = [[0.0] * len(free) for _ in range(len(free))]
    rhs = [0.0] * len(free)
    for nd in free:
        rhs[fi[nd]] = b[idx[nd]]
        for nd2 in free:
            K[fi[nd]][fi[nd2]] = A[idx[nd]][idx[nd2]]
    # 高斯消元（规模 12x12，无需外部依赖）
    for i in range(len(free)):
        p = max(range(i, len(free)), key=lambda r: abs(K[r][i]))
        K[i], K[p] = K[p], K[i]
        rhs[i], rhs[p] = rhs[p], rhs[i]
        piv = K[i][i]
        for j in range(i, len(free)):
            K[i][j] /= piv
        rhs[i] /= piv
        for r in range(len(free)):
            if r == i or K[r][i] == 0.0:
                continue
            f = K[r][i]
            for j in range(i, len(free)):
                K[r][j] -= f * K[i][j]
            rhs[r] -= f * rhs[i]

    v = {nd: rhs[fi[nd]] for nd in free}
    v["SSD"] = 0.0
    out = {}
    for k in range(ref.N):
        iv = (v[f"S{k}"] - v["SSD"]) / ref.K(k, RC_TEST)
        out[f"pin{ref.TAPS[k][0]}"] = iv
    return out


def crossover(ref, r_pre, r_mb, r_feed):
    """二分找"每针 <= LIMIT"的临界 r_c（返回 ohm）。"""
    global RC_TEST
    lo, hi = 0.0, 20.0
    for _ in range(200):
        mid = (lo + hi) / 2
        RC_TEST = mid          # solve() 在调用时读全局，故此处赋值即生效
        # 触点电阻上升 => 电流下降 => 临界值在 lo 这一侧
        if max(solve(ref, r_pre, r_mb, r_feed).values()) > LIMIT:
            lo = mid
        else:
            hi = mid
    RC_TEST = 30.0e-3
    return (lo + hi) / 2


def main() -> int:
    ref = load_ref()

    r_pre = R(6.8456, 1.0, T_OUTER) + R(4.0 + SEG_M_SRC, 0.8, T_OUTER)
    r_mb = R(SEG_M_B, 0.8, T_OUTER)

    print("=" * 88)
    print("R9-① 电学重算（节点法, 分支点 M 拆开建模）")
    print("=" * 88)
    print(f"模型来源: {os.path.relpath(REF, REPO)}")
    print(f"分支点 M = ({X_M},1.50)  轨 (17.05,1.5)->(31.5,1.5) w=0.8 F.Cu")
    print(f"  SRC->M {R(4.0+SEG_M_SRC,0.8,T_OUTER)*1e3+R(6.8456,1.0,T_OUTER)*1e3:.3f} mOhm "
          f"(含 6.8456@1.0 + {4.0+SEG_M_SRC:.2f}@0.8)")
    print(f"  M->B   {r_mb*1e3:.3f} mOhm  ({SEG_M_B:.2f} mm @ 0.8)")
    print(f"  合计 {r_pre*1e3 + r_mb*1e3:.3f} mOhm  vs 参考模块 TRUNK "
          f"{ref.TRUNK*1e3:.3f} mOhm  (必须一致)\n")

    # --- 校核：复现 plan §2.4 两行数字 -------------------------------------
    # 注意：参考模块 crossover() 返回毫欧（见其 docstring "返回 mOhm 阈值"），
    # 本脚本自己的 crossover() 返回欧姆——两者量纲不同，不可混用。
    print("(0) 校核 —— 用参考模型复现 plan §2.4")
    for label, fr_mohm, exp_a, exp_x in (("plan 1.6 mm", 17.80, 0.4913, 27.70),
                                         ("plan 2.0 mm", 14.92, 0.4808, 24.99)):
        c = ref.currents(fr_mohm * 1e-3, I_TOTAL, RC_TEST)
        x = ref.crossover(fr_mohm * 1e-3, I_TOTAL, LIMIT)      # mOhm
        ok = ("一致" if abs(max(c.values()) - exp_a) < 2e-4
              and abs(x - exp_x) < 0.05 else "不一致")
        print(f"  {label}: feed={fr_mohm:6.2f} mOhm -> max pin {max(c.values()):.4f} A "
              f"(plan {exp_a}) ; crossover {x:6.2f} mOhm (plan {exp_x})  [{ok}]")

    # --- 本方案各线宽 -------------------------------------------------------
    print(f"\n(1) 本方案：M->S8 = In1 主干 {TRUNK_L:.2f} mm @ w + F.Cu 顶短接 {STUB_L:.2f} mm @ "
          f"{STUB_W} mm")
    print(f"{'w':>5} | {'R主干':>7} {'R短接':>7} {'R(M->S8)':>8} | {'max pin @r_c=30mOhm':>20} "
          f"| {'占 0.5A':>7} | {'交叉点 r_c':>10}")
    results = {}
    for w in (1.60, 1.65, 1.70, 1.75, 2.00):
        r_trunk = R(TRUNK_L, w, T_INNER)
        r_stub = R(STUB_L, STUB_W, T_OUTER)
        r_feed = r_trunk + r_stub
        cur = solve(ref, r_pre, r_mb, r_feed)
        xc = crossover(ref, r_pre, r_mb, r_feed) * 1e3
        results[w] = (r_feed, max(cur.values()), xc)
        print(f"{w:5.2f} | {r_trunk*1e3:7.3f} {r_stub*1e3:7.3f} {r_feed*1e3:8.3f} "
              f"| {max(cur.values()):20.4f} A | {max(cur.values())/LIMIT*100:6.1f} % "
              f"| {xc:8.2f} mOhm")

    print("\n(2) 对照 plan §2.4 的两行（同一模型、同一 r_c=30 mOhm、同一 3.0 A 总电流）")
    print(f"{'参照':<16} | {'R(M->S8)':>8} | {'max pin':>9} | {'占 0.5A':>7} | {'交叉点':>8}")
    for label, fr_mohm in (("plan 1.6 mm", 17.80), ("plan 2.0 mm", 14.92)):
        cur = ref.currents(fr_mohm * 1e-3, I_TOTAL, RC_TEST)
        print(f"{label:<16} | {fr_mohm:8.2f} | {max(cur.values()):9.4f} A "
              f"| {max(cur.values())/LIMIT*100:6.1f} % "
              f"| {ref.crossover(fr_mohm*1e-3, I_TOTAL, LIMIT):6.2f}")

    print("\n(3) V0 as-is（无第二馈入，参照基准）")
    c0 = ref.currents(None, I_TOTAL, RC_TEST)
    x0 = ref.crossover(None, I_TOTAL, LIMIT)          # mOhm
    print(f"  max pin {max(c0.values()):.4f} A ({max(c0.values())/LIMIT*100:.1f} %) ; "
          f"crossover {x0:.2f} mOhm")

    # --- 结论 --------------------------------------------------------------
    w_best = 1.60
    r_feed, peak, xc = results[w_best]
    print("\n" + "=" * 88)
    print("结论")
    print("=" * 88)
    print(f"  落地线宽 w={w_best:.2f} mm -> R(M->S8) = {r_feed*1e3:.3f} mOhm")
    print(f"  峰值单针 = {peak:.4f} A  ({peak/LIMIT*100:.1f} % of {LIMIT} A)"
          f"  -> {'达标' if peak <= LIMIT else '超标'}")
    print(f"  交叉点 r_c = {xc:.2f} mOhm  (plan 1.6 mm 行 = 27.70 mOhm, "
          f"plan 2.0 mm 行 = 24.99 mOhm)")
    print(f"  相对 V0 as-is: 峰值 {max(c0.values()):.4f} A -> {peak:.4f} A "
          f"(降 {(1-peak/max(c0.values()))*100:.1f} %)"
          f" ; 交叉点 {x0:.2f} -> {xc:.2f} mOhm")
    print(f"\n  注：plan 的行按 feed_res_top 挂在节点 B 建模；本方案分支点在 M，")
    print(f"      M->B 另有 {r_mb*1e3:.3f} mOhm 轨阻，此处已按真实拓扑拆开，故数字与")
    print(f"      plan 表格不可直接相减。plan 1.6 mm 行仍为本方案可行宽度下的上界参照。")
    return 0


if __name__ == "__main__":
    sys.exit(main())