# J2 封装库焊盘角不一致（90° 冗余旋转）——发现、修复与回归检查

- 日期：2026-09-15
- 来源：第三轮独立审计（2026-09-15 快照）「尚需处理的问题」第 2 条（P2）
- 状态：**已修复并关闭**（本仓库；当前板与已导出 Gerber 从未受影响）
- 关联提交：`736fe97`（库角度修复 + 回归脚本 + 本报告）

## 1. 现象

第三轮独立审计报告：用 KiCad 从 `libraries/Production.pretty/` 重新加载当前 J2 封装，
放到与板上 J2 相同的 `(25.35,14)` / `90°` 姿态后，**全部 67 个焊盘的放置角与板内嵌副本相差 90°**，
其中 pad 5 / pad 7（`PER3_N` / `PER3_P`）实铜**重叠 0.31497 mm²**。

本仓库复现（`tools/verify_j2_library_equivalence.py`，修复前）：

```
  FAIL  library-reload: pad 5/7 copper overlap = 0.314970 mm^2 (must be ~0)
  FAIL  library-reload: pad 5 bbox = 0.3000 x 1.5500 mm (expect 1.5500 x 0.3000)
        pad 1: symmetric diff 6.47274 mm^2
        pad 10..：symmetric diff 0.75 mm^2 …
j2-library-equivalence: FAIL (4)
```

数值与审计报告完全一致（`0.31497 mm²`）。

## 2. 根因

两种文件格式的焊盘角语义不同：

| 文件 | 焊盘 `(at x y ANGLE)` 中的角度 |
| --- | --- |
| `.kicad_mod`（库） | **相对角**：相对封装本体，不含放置旋转 |
| `.kicad_pcb`（板内嵌副本） | **绝对角**：= 相对角 + 封装放置旋转（KiCad 写板时已折算） |

本工程 J2 放置姿态为 `(25.35,14)` / `rot 90°`，因此板内副本写出的绝对角是 `90°`，
其**等价相对角应为 `0°`**；而库文件里 67 个焊盘全部写成了 `90°`（等于把绝对角误当相对角保存），
于是"板内 90°（相对 0 + 放置 90）"与"库重放 180°（相对 90 + 放置 90）"相差 90°。

几何后果：焊盘尺寸 `0.30 × 1.55`，`1.55` 是**金手指长边（沿插入方向）**，`0.30` 是沿 `0.5 mm` 排列轴的宽度。
多转 90° 后长边落到排列轴上，相邻焊盘（中心距 `0.5001 mm`）互相重叠
`(1.55 − 0.5001) × 0.30 = 0.31497 mm²` —— pad 5/7 恰为 `PER3_N`/`PER3_P`，重放几何会短接该差分对。

## 3. 影响边界（重要）

- **当前 PCB、当前 Gerber、当前钻孔/钢网输出均不受影响**：它们使用板内嵌副本（绝对角 `90°`，渲染正确），
  审计报告亦明确"当前 PCB 和新生成的 Gerber 没有这个问题"。
- 风险只发生在**从库更新封装、重新放置或用库重建 PCB** 的路径上；本工程 `PCIe_to_M2.kicad_pro`
  把 `lib_footprint_mismatch` 设为 `ignore`，自动 DRC 不会提示该不一致。
- 并非 2026-09-14 的端固定焊盘旋转整改引入：`148026d`、`77dba2c`、`4d1cb21`、`ccc8b66` 各版本库文件中
  该 67 个 `90°` 角均存在（历史一致），属**长期潜伏的库约定错误**。

## 4. 修复

只改库文件 `libraries/Production.pretty/UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195.kicad_mod`：
67 个焊盘的相对角 `90° → 0°`（位置、尺寸、原语、丝印/装配图形、`F.Paste` 全部不动）。
因库与板内副本的焊盘位置、尺寸、自定义原语坐标本就逐字段相同，
归零相对角后"库重放（相对 0 + 放置 90）"≡"板内副本（绝对 90）"。

**未改动**：PCB 任何铜/阻焊/钢网/丝印、封装库其他文件、原理图、叠层、网络。

## 5. 回归检查（新增）

`tools/verify_j2_library_equivalence.py` —— 用 KiCad 自己的封装加载器把库封装放到板上 J2 的
相同姿态，逐焊盘比较角度、全局位置与 `F.Cu` 铜多边形（对称差面积），并单独断言 pad 5/7 无重叠、
pad 5 外框为 `1.5500 × 0.3000 mm`。

```
PCIE_M2_KICAD_PYTHON=1 python3 tools/verify_j2_library_equivalence.py
```

现状输出（修复后）：

```
  PASS  board contains footprint J2
  PASS  library footprint 'UMAX_91302-42-067RDM_M2_M-Key_4.2mm_JLC_C601195' loads from Production.pretty
  info  J2 pose = (25.35) rot 90.0 deg
  PASS  pad set identical (67 pads)
  PASS  all pad angles equal after identical placement (0 mismatch)
  PASS  all pad global positions equal (0 mismatch)
  PASS  all pad F.Cu polygons equivalent (max symmetric diff <= 1e-09 mm^2, 0 bad)
  PASS  board: pad 5/7 copper overlap = 0.000000 mm^2 (must be ~0)
  PASS  library-reload: pad 5/7 copper overlap = 0.000000 mm^2 (must be ~0)
  PASS  board: pad 5 bbox = 1.5500 x 0.3000 mm (expect 1.5500 x 0.3000)
  PASS  library-reload: pad 5 bbox = 1.5500 x 0.3000 mm (expect 1.5500 x 0.3000)
j2-library-equivalence: PASS
```

把库临时换回 `HEAD` 版本时该脚本返回 `FAIL (4)`（重叠 `0.314970 mm²`），即脚本对该缺陷有检出能力。

## 6. 关于 `lib_footprint_mismatch = ignore`

审计建议"修复库后恢复该检查或建立明确的等价校验"。实测：把该项临时改为 `error` 后，
DRC 报 23 项 `lib_footprint_mismatch`，**逐项核查后 J2 已不在其中**（修复生效）；
其余 23 项均为 KiCad 标准库版本漂移（与生产几何无关，不属本项目交付物），
故该项**维持 `ignore`**，改由上面这条**针对 J2（安全相关）的显式等价回归脚本**承担校验职责，
脚本可随时复跑、且在缺陷存在时必然失败。

## 7. 措辞边界

本项为可复现的库约定错误，记录中不使用「误报 / 放行 / 豁免」等表述；
"当前板与 Gerber 未受影响"是对象区分（板内副本 vs 库文件），不构成对任何下游检查的免检结论。
