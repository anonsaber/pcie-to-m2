#!/usr/bin/env python3
"""KiCad 网络名口径适配（工程网络名 ↔ 板上完整网络名）。

背景
----
KiCad 的网络名是「图纸层级路径 + 标签名」。根图纸路径是 "/"，因此单页原理图里
写着 `GND` 的标签，在 PCB 上会以 `/GND` 存盘 —— 这也是「从原理图更新 PCB」
写出来的规范结果。

本仓库在整改⑨之前，板上网络名一直是去掉前缀的短名（与原理图网表不一致），
导致 `kicad-cli pcb drc --schematic-parity` 报 141 项 net_conflict。
整改后 PCB 采用 KiCad 规范存法（带前缀），本模块提供两件工具，使既有审计脚本
继续以**工程网络名**书写，同时与板上的规范名正确对应：

* :func:`find_net` —— 按工程网络名（或完整名）在板上查网络，两者都找不到时返回
  ``None``，不会静默回退到别的网络。
* :func:`short_net` / :func:`net_of` —— 把板上完整网络名还原为工程网络名，
  供与规格表、设计文档（AGENTS 约定的裸名）逐字比较。

这不是放宽断言：比较仍然是**逐字相等**，只是先按 KiCad 自己的规则把根图纸路径
前缀去掉；层级图纸网络（如 ``/Sheet1/FOO``）去掉后仍带 ``/``，不会与任何工程
网络名相等，因此不会造成误判通过。
"""

from __future__ import annotations

ROOT_PREFIX = "/"


def short_net(name: str) -> str:
    """去掉根图纸层级前缀，得到工程网络名。"""
    if not name:
        return name
    if name.startswith(ROOT_PREFIX) and ROOT_PREFIX not in name[1:]:
        return name[1:]
    return name


def full_net(name: str) -> str:
    """补上根图纸层级前缀，得到 KiCad 规范网络名。"""
    if not name or name.startswith(ROOT_PREFIX):
        return name
    return ROOT_PREFIX + name


def net_of(item) -> str:
    """取 PCB 对象（焊盘/走线/过孔/铺铜）的工程网络名。"""
    return short_net(item.GetNetname())


def find_net(board, name: str):
    """按工程网络名或 KiCad 完整名查找网络；找不到返回 None。"""
    for candidate in (name, full_net(name)):
        net = board.FindNet(candidate)
        if net is not None:
            return net
    return None
