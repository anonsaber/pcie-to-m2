# 参考资料本地化 CHECKSUMS（2026-09-16 登记）

> 由 `docs/reference/external_audit_round4/EXTERNAL_AUDIT_RETROSPECTIVE_2026-09-16.md` §4.3 建议：
> 本地化参考 PDF 必须登记 sha256，以便日后核验「这份 PDF 是否被替换过」。
>
> 本文件由 `python3 tools/checksum_datasheets.py` 生成（若该脚本尚未存在，用命令
> `find datasheet datasheets -name '*.pdf' -exec sha256sum {} \; | sort -k2` 手工复核）。

## datasheet/（2026-09-16 `55f3de3` 新增，外部审计本地化的资料）

| 文件 | sha256 | 备注 |
| --- | --- | --- |
| `datasheet/CENKER_CKST_series.pdf` | `e11506808f10e3bb6bd8bb2e4c3588ca51fdeacfc3ddaacae15e9dde726711e8` | CENKER CKST 系列电感（本板 L1 所在系列），L1 风险边界文档所引 |
| `datasheet/Foxconn_317-0000-2273_M2_customer_drawing.pdf` | `5942af98fc3f546c3ed288a21b11757e3b964288147ba1971383add9164fc011` | Foxconn M.2 客户图纸，DIM.P 权威口径来源 |
| `datasheet/Richtek_RT8296A_DS8296A-07.pdf` | `f5e3fd50e9f5ef4ee32611ebf9f80602563df2fedc92985a501a1d910d2a9002` | **与 `datasheets/richtek/RT8296A_DS8296A-07.pdf` 完全相同**（同 sha），见下方重复登记 |
| `datasheet/Richtek_RT8296A_DS8296A-08.pdf` | `85858772535806811e8635ed58412c76f5a3448b11ec88dd3d21abf34c2f8b38` | RT8296A DS8296A-08 版，比 -07 更新 |
| `datasheet/TE_2199230_customer_drawing.pdf` | `3e2f380fe945f5246122692dd3ab7dc4926c343c7155346eac803b4b251ac7e2` | **与 `datasheets/te/TE_2199230_customer_drawing_sparkfun.pdf` 完全相同**（同 sha），见下方重复登记 |
| `datasheet/UMAX_91302-42-067RDM_C601195.pdf` | `ab0faa12d1fead79232dc4e3a4b5fb87f43b56e4a7934cf4fd9ace6224fcf3a9` | **与 `datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf` 完全相同**（同 sha），见下方重复登记 |
| `datasheet/Viking_M2_2260_PSFEM4xxxxCxxx.pdf` | `75accc99c93ac6db17da0fbfb90c5fd67d2e379b4cda6fd9be7c7b8cf74e6931` | Viking M.2 2260 模块图 |

## datasheets/（2026-09-16 之前已有，保留登记）

| 文件 | sha256 | 备注 |
| --- | --- | --- |
| `datasheets/axelite/AX3484.pdf` | `69604e4f10dba5ef4d9e4c5bafdd248e65446adcaf16629ef6289833dfb27f9f` | AX3484 |
| `datasheets/richtek/RT8296A_DS8296A-07.pdf` | `f5e3fd50e9f5ef4ee32611ebf9f80602563df2fedc92985a501a1d910d2a9002` | 与 `datasheet/Richtek_RT8296A_DS8296A-07.pdf` **相同**（重复副本） |
| `datasheets/te/TE_2199230_customer_drawing_sparkfun.pdf` | `3e2f380fe945f5246122692dd3ab7dc4926c343c7155346eac803b4b251ac7e2` | 与 `datasheet/TE_2199230_customer_drawing.pdf` **相同**（重复副本） |
| `datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf` | `ab0faa12d1fead79232dc4e3a4b5fb87f43b56e4a7934cf4fd9ace6224fcf3a9` | 与 `datasheet/UMAX_91302-42-067RDM_C601195.pdf` **相同**（重复副本） |

## 已知重复（同 sha 不同路径，**待决定合并方向**）

`datasheet/`（新，外部审计创建，单数）与 `datasheets/`（旧，我方命名，复数）两个目录并存，其中 **3 份 PDF 内容完全相同**（RT8296A-07、TE_2199230、UMAX C601195），另 4 份为**新增**（CENKER、Foxconn 317、RT8296A-08、Viking M.2 2260）。

**2026-09-16 状态**：双目录并存，未做合并。若日后要统一命名，推荐方向：**把 `datasheet/` 新增的 4 份真正新增的资料，移动到 `datasheets/` 对应子目录**，然后删除 `datasheet/` 空目录。理由：
1. `datasheets/` 已是我方仓库既有命名（复数），`datasheet/` 是外部审计新建的（单数），**应以我方既有目录为准**；
2. 3 份重复内容在 `datasheets/` 已有对应子目录（`richtek/`、`te/`、`umax/`），合并到子目录语义更清晰；
3. 合并后删除 3 个重复副本，减少 3 份文件体积。

此合并属于仓库结构整理任务，**不产生设计/制造输出影响**，但需要处理 `tools/` 或 `docs/` 中若有引用 `datasheets/umax/` 等路径的脚本/文档（合并前需 `grep -r "datasheets/" tools/ docs/` 检查）。
