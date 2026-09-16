# `datasheet/` / `datasheets/` 双目录 PDF 哈希登记（sha256）

**日期**：2026-09-16 ｜ **登记对象**：外部审计 `55f3de3` 新增的 `datasheet/`（7 份）与仓库既有 `datasheets/`（4 份 PDF）
**目的**：任何被反复引用的本地资料应登记哈希，便于日后核验「这份 PDF 是否被替换过」（`sha256sum <file>` 对照下表）。

## 单数 `datasheet/`（`55f3de3` 新增；**2026-09-16 已按负责人裁决合并进复数 `datasheets/`，本目录已删除**）

| 文件（合并后现路径） | 文件 sha256 | 说明 |
|---|---|---|
| `datasheets/cenker/CENKER_CKST_series.pdf`（原 `datasheet/CENKER_CKST_series.pdf`，git mv） | `e11506808f10e3bb6bd8bb2e4c3588ca51fdeacfc3ddaacae15e9dde726711e8` | CENKER CKST 系列电感（本板 L1 所在系列），L1 风险边界文档所引 |
| `datasheets/foxconn/Foxconn_317-0000-2273_M2_customer_drawing.pdf`（原 `datasheet/Foxconn_317-0000-2273_M2_customer_drawing.pdf`，git mv） | `5942af98fc3f546c3ed288a21b11757e3b964288147ba1971383add9164fc011` | Foxconn M.2 客户图纸，DIM.P 权威口径来源 |
| ~~`datasheet/Richtek_RT8296A_DS8296A-07.pdf`~~（已删，重复副本） | `f5e3fd50e9f5ef4ee32611ebf9f80602563df2fedc92985a501a1d910d2a9002` | **与 `datasheets/richtek/RT8296A_DS8296A-07.pdf` 完全相同**（同 sha），见下方合并登记 |
| `datasheets/richtek/RT8296A_DS8296A-08.pdf`（原 `datasheet/Richtek_RT8296A_DS8296A-08.pdf`，git mv） | `85858772535806811e8635ed58412c76f5a3448b11ec88dd3d21abf34c2f8b38` | RT8296A DS8296A-08 版，比 -07 更新 |
| ~~`datasheet/TE_2199230_customer_drawing.pdf`~~（已删，重复副本） | `3e2f380fe945f5246122692dd3ab7dc4926c343c7155346eac803b4b251ac7e2` | **与 `datasheets/te/TE_2199230_customer_drawing_sparkfun.pdf` 完全相同**（同 sha），见下方合并登记 |
| ~~`datasheet/UMAX_91302-42-067RDM_C601195.pdf`~~（已删，重复副本） | `ab0faa12d1fead79232dc4e3a4b5fb87f43b56e4a7934cf4fd9ace6224fcf3a9` | **与 `datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf` 完全相同**（同 sha），见下方合并登记 |
| `datasheets/viking/Viking_M2_2260_PSFEM4xxxxCxxx.pdf`（原 `datasheet/Viking_M2_2260_PSFEM4xxxxCxxx.pdf`，git mv） | `75accc99c93ac6db17da0fbfb90c5fd67d2e379b4cda6fd9be7c7b8cf74e6931` | Viking M.2 2260 模块图 |

## 复数 `datasheets/`（既有目录，保留登记）

| 文件 | 文件 sha256 | 说明 |
|---|---|---|
| `datasheets/axelite/AX3484.pdf` | `69604e4f10dba5ef4d9e4c5bafdd248e65446adcaf16629ef6289833dfb27f9f` | AX3484 |
| `datasheets/richtek/RT8296A_DS8296A-07.pdf` | `f5e3fd50e9f5ef4ee32611ebf9f80602563df2fedc92985a501a1d910d2a9002` | （合并前注：原与单数 `datasheet/Richtek_RT8296A_DS8296A-07.pdf` 重复，副本已删） |
| `datasheets/richtek/RT8296A_DS8296A-08.pdf` | `85858772535806811e8635ed58412c76f5a3448b11ec88dd3d21abf34c2f8b38` | （2026-09-16 合并自单数 `datasheet/`） |
| `datasheets/te/TE_2199230_customer_drawing_sparkfun.pdf` | `3e2f380fe945f5246122692dd3ab7dc4926c343c7155346eac803b4b251ac7e2` | （合并前注：原与单数 `datasheet/TE_2199230_customer_drawing.pdf` 重复，副本已删） |
| `datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf` | `ab0faa12d1fead79232dc4e3a4b5fb87f43b56e4a7934cf4fd9ace6224fcf3a9` | （合并前注：原与单数 `datasheet/UMAX_91302-42-067RDM_C601195.pdf` 重复，副本已删） |
| `datasheets/cenker/CENKER_CKST_series.pdf` | `e11506808f10e3bb6bd8bb2e4c3588ca51fdeacfc3ddaacae15e9dde726711e8` | （2026-09-16 合并自单数 `datasheet/`） |
| `datasheets/foxconn/Foxconn_317-0000-2273_M2_customer_drawing.pdf` | `5942af98fc3f546c3ed288a21b11757e3b964288147ba1971383add9164fc011` | （2026-09-16 合并自单数 `datasheet/`） |
| `datasheets/viking/Viking_M2_2260_PSFEM4xxxxCxxx.pdf` | `75accc99c93ac6db17da0fbfb90c5fd67d2e379b4cda6fd9be7c7b8cf74e6931` | （2026-09-16 合并自单数 `datasheet/`） |

## 重复副本识别（合并前取证记录）

`datasheet/`（`55f3de3` 新增，单数）与 `datasheets/`（既有，复数）两个目录并存，其中 **3 份 PDF 内容完全相同**（RT8296A-07、TE_2199230、UMAX C601195），另 4 份为**新增**（CENKER、Foxconn 317、RT8296A-08、Viking M.2 2260）。

## 合并记录（2026-09-16，负责人裁决：「合并。使用唯一的一个目录」）

**裁决方向**：保留复数 `datasheets/`（我方既有命名、被 `.kicad_pcb`/`.kicad_sch`/`tools/`/`docs/` 全量引用），单数 `datasheet/` 目录删除。

**执行**：
1. 4 份真正新增资料 `git mv` 进 `datasheets/` 对应子目录（沿用既有「按厂商命名子目录」约定，见 `datasheets/{axelite,richtek,te,umax}/`）：
   - `CENKER_CKST_series.pdf` → `datasheets/cenker/`
   - `Foxconn_317-0000-2273_M2_customer_drawing.pdf` → `datasheets/foxconn/`
   - `RT8296A_DS8296A-08.pdf` → `datasheets/richtek/`（既有厂商目录，与 -07 并存）
   - `Viking_M2_2260_PSFEM4xxxxCxxx.pdf` → `datasheets/viking/`
2. 3 份重复副本（RT8296A-07 / TE_2199230 / UMAX C601195）从 `datasheet/` 删除（内容已在 `datasheets/{richtek,te,umax}/` 保留，sha 不变）；
3. `datasheet/` 目录移除。

**引用检查（合并前 `grep -rn "datasheet/" tools/ docs/`）**：除本登记文件与复盘文档（§4.3）外，**仓库无任何脚本/文档引用单数 `datasheet/` 路径**，故合并零断链。

**结果**：`datasheets/` 成为唯一目录；git 记录：4 rename + 3 delete。
