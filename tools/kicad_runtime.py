#!/usr/bin/env python3
"""Cross-platform KiCad runtime resolution for tools/ scripts.

单一可信源：定位 KiCad 自带 Python、``pcbnew`` 模块与 ``kicad-cli``。
探测顺序（找不到即 fail-closed，非零退出）：

``ensure_pcbnew()``（在 ``import pcbnew`` 之前调用）::

  1. ``PCIE_M2_KICAD_PYTHON=1`` → 信任当前解释器（保留的逃生舱，直接返回，
     但仍补挂 KiCad 自带 site-packages（若存在））。
  2. 把 KiCad 自带 site-packages 挂到 ``sys.path``（macOS app bundle 存在时；
     其他平台为空操作）。
  3. 当前解释器已能 import ``pcbnew``（Debian/Ubuntu 系统 python 的
     dist-packages，或挂载 site 后可解析）→ 直接返回，不换解释器。
  4. 否则若找到 KiCad 自带 Python（macOS app bundle，按版本 glob）→
     re-exec 进该解释器。
  5. 否则 fail-closed，报出可操作的错误信息。

``kicad_cli()``::

  1. ``PCIE_M2_KICAD_CLI`` 环境变量（显式指定必须存在，否则 fail-closed）。
  2. ``PATH`` 上的 ``kicad-cli``。
  3. macOS app bundle 内的 ``kicad-cli``。
  4. fail-closed。

历史背景：各脚本曾硬编码 macOS 路径（``/Applications/KiCad/...``），
Linux 上必须手工设置 ``PCIE_M2_KICAD_*`` 逃生舱才能跑门禁；2026-10-13
统一改为本模块的跨平台探测，逃生舱保留且优先级不变。
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

_MACOS_ROOT = Path("/Applications/KiCad/KiCad.app/Contents")
_SITE_REL = Path(
    "Frameworks/Python.framework/Versions/3.9/lib/python3.9/site-packages"
)
_PY_REL = Path("Frameworks/Python.framework/Versions/3.9/bin/python3.9")


def _bundle_root() -> Path:
    """KiCad app bundle 的 Contents 目录（可用 PCIE_M2_KICAD_ROOT 覆盖）。"""
    return Path(os.environ.get("PCIE_M2_KICAD_ROOT", str(_MACOS_ROOT)))


def _add_site() -> None:
    """把 KiCad 自带 site-packages 挂到 ``sys.path``（不存在则空操作）。"""
    site = _bundle_root() / _SITE_REL
    if site.is_dir() and str(site) not in sys.path:
        sys.path.insert(0, str(site))


def _bundled_python() -> Path | None:
    """KiCad 自带 Python 解释器；优先历史路径 3.9，否则取版本 glob 的最后一个。"""
    preferred = _bundle_root() / _PY_REL
    if preferred.is_file():
        return preferred
    versions = _bundle_root() / "Frameworks/Python.framework/Versions"
    if versions.is_dir():
        # 排除 python3-config、python3.11-config 等配置工具，只保留解释器
        candidates = sorted(
            p for p in versions.glob("*/bin/python3*")
            if p.is_file()
            and p.name.startswith("python3")
            and "-config" not in p.name
            and p.stat().st_mode & 0o111  # 可执行
        )
        if candidates:
            return candidates[-1]
    return None


def _pcbnew_importable() -> bool:
    """当前解释器能否真正加载 pcbnew。

    ``find_spec`` 只能证明模块**可解析**，无法证明 native 扩展能加载：一份
    残缺或 ABI 不匹配的 ``pcbnew.py`` 会让 find_spec 成功而 ``import pcbnew``
    在加载 ``_pcbnew`` C 扩展时 ImportError。这里做一次真实 import，失败则
    回落到自带 Python 分支，而不是带着坏解释器直接返回。
    """
    try:
        import pcbnew as _pcbnew_probe  # noqa: F401
    except Exception:
        return False
    return True


def ensure_pcbnew() -> None:
    """保证随后的 ``import pcbnew`` 可用（必要时 re-exec 进 KiCad Python）。"""
    already = os.environ.get("PCIE_M2_KICAD_PYTHON") == "1"
    _add_site()
    if already or _pcbnew_importable():
        return
    bundled = _bundled_python()
    if bundled is not None:
        env = dict(os.environ, PCIE_M2_KICAD_PYTHON="1")
        os.execve(str(bundled), [str(bundled), *sys.argv], env)
    raise SystemExit(
        "pcbnew 不可用：未找到 KiCad 自带 Python，且当前解释器 "
        f"({sys.executable}) 也没有 pcbnew 模块。请安装 KiCad（含 Python "
        "绑定），或设置 PCIE_M2_KICAD_PYTHON=1 指定已提供 pcbnew 的解释器。"
    )


def kicad_cli() -> Path:
    """解析 ``kicad-cli`` 可执行文件路径（按上文顺序探测，fail-closed）。"""
    env = os.environ.get("PCIE_M2_KICAD_CLI")
    if env:
        path = Path(env)
        if not path.is_file():
            raise SystemExit(f"PCIE_M2_KICAD_CLI 指向不存在的文件: {path}")
        return path
    found = shutil.which("kicad-cli")
    if found:
        return Path(found)
    bundled = _bundle_root() / "MacOS/kicad-cli"
    if bundled.is_file():
        return bundled
    raise SystemExit(
        "找不到 kicad-cli：请安装 KiCad，或设置 PCIE_M2_KICAD_CLI，"
        "或把 kicad-cli 加入 PATH。"
    )


__all__ = ["ensure_pcbnew", "kicad_cli"]
