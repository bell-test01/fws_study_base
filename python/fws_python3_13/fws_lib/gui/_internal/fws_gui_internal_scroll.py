"""
Summary:
    スクロールバー生成および連動設定の共通ヘルパーモジュール。
Description:
    対象ウィジェットに対して縦・横スクロールバーを生成し、
    外枠コンテナへの grid 配置と双方向スクロール連動の設定を行います。
Attachment:
    なし
Version:
    2.3.0.1
"""
#region imports
import tkinter as tk
from tkinter import ttk
from typing import Any
#endregion

#region Public Functions
def attach_scrollbars(
    container: tk.Misc,
    target: tk.Misc,
    enable_vertical: bool = True,
    enable_horizontal: bool = True,
) -> tuple[ttk.Scrollbar | None, ttk.Scrollbar | None]:
    """
    Summary:
        対象ウィジェットに縦横スクロールバーを生成・連動させ、containerへgrid配置します。
    Description:
        指定された軸の ttk.Scrollbar を生成して container の grid（縦は row=0, column=1、
        横は row=1, column=0）へ配置し、target の yscrollcommand / xscrollcommand を連動させます。
    Args:
        container: tk.Misc - スクロールバーと対象ウィジェットを格納する親コンテナ。
        target: tk.Misc - yview / xview および yscrollcommand / xscrollcommand を備えたウィジェット。
        enable_vertical: bool - 垂直スクロールバーを有効にする場合は True。
        enable_horizontal: bool - 水平スクロールバーを有効にする場合は True。
    Returns:
        tuple[ttk.Scrollbar | None, ttk.Scrollbar | None] - (垂直スクロールバー, 水平スクロールバー) のタプル。無効な軸は None。
    """
    scb_vertical: ttk.Scrollbar | None = None
    scb_horizontal: ttk.Scrollbar | None = None
    config_kwargs: dict[str, Any] = {}

    # 本体ウィジェットが (row=0, column=0) に配置される前提で、右隣(0, 1)へ縦・下段(1, 0)へ横スクロールバーを配置
    if enable_vertical:
        scb_vertical = ttk.Scrollbar(
            container,
            orient=tk.VERTICAL,
            command=target.yview,  # type: ignore[attr-defined]
        )
        config_kwargs["yscrollcommand"] = scb_vertical.set
        scb_vertical.grid(row=0, column=1, sticky=tk.NS)

    if enable_horizontal:
        scb_horizontal = ttk.Scrollbar(
            container,
            orient=tk.HORIZONTAL,
            command=target.xview,  # type: ignore[attr-defined]
        )
        config_kwargs["xscrollcommand"] = scb_horizontal.set
        scb_horizontal.grid(row=1, column=0, sticky=tk.EW)

    if config_kwargs:
        target.configure(**config_kwargs)

    return scb_vertical, scb_horizontal
#endregion
