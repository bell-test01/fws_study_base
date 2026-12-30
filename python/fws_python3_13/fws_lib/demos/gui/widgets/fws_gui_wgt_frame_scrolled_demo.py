"""
Summary:
    fws_gui_wgt_frame_scrolled 単体動作確認デモモジュール。
Description:
    FwsFrameScrolled の縦横スクロールバー・マウスホイール連動、および
    scroll_to_top / scroll_to_bottom 操作を確認するデモUIを構築します。
Attachment:
    fws_tools/tkinter/fws_dev_preview/docs_fws_dev_preview/implementation_plan.md
Version:
    1.0.0.0
"""

from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.widgets import fws_gui_wgt_frame_scrolled


def _on_scroll_top_click(
    fws_frame_scrolled_obj: fws_gui_wgt_frame_scrolled.FwsFrameScrolled,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        スクロール領域を先頭へ移動します。
    Description:
        FwsFrameScrolled.scroll_to_top() を呼び出し、実行ログを記録します。
    Args:
        fws_frame_scrolled_obj: fws_gui_wgt_frame_scrolled.FwsFrameScrolled - 対象スクロールフレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_frame_scrolled_obj.scroll_to_top()
    log_callback("FwsFrameScrolled", "scroll_to_top() 実行")


def _on_scroll_bottom_click(
    fws_frame_scrolled_obj: fws_gui_wgt_frame_scrolled.FwsFrameScrolled,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        スクロール領域を末尾へ移動します。
    Description:
        FwsFrameScrolled.scroll_to_bottom() を呼び出し、実行ログを記録します。
    Args:
        fws_frame_scrolled_obj: fws_gui_wgt_frame_scrolled.FwsFrameScrolled - 対象スクロールフレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_frame_scrolled_obj.scroll_to_bottom()
    log_callback("FwsFrameScrolled", "scroll_to_bottom() 実行")


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsFrameScrolled の縦横スクロール単体動作確認ステージを構築します。
    Description:
        content_frame 内に幅広ラベルと複数行ラベルを配置し、スクロールバー連動と
        scroll_to_top / scroll_to_bottom ボタン操作を確認できるデモUIを構築します。
    Args:
        parent: ttk.Frame - デモウィジェット配置先の親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)

    frm_root: ttk.Frame = ttk.Frame(parent)
    frm_root.grid(row=0, column=0, sticky=tk.NSEW)
    frm_root.columnconfigure(0, weight=1)
    frm_root.rowconfigure(1, weight=1)

    frm_toolbar: ttk.Frame = ttk.Frame(frm_root)
    frm_toolbar.grid(row=0, column=0, pady=(0, 8), sticky=tk.EW)

    fws_frame_scrolled_obj: fws_gui_wgt_frame_scrolled.FwsFrameScrolled = (
        fws_gui_wgt_frame_scrolled.FwsFrameScrolled(frm_root)
    )
    fws_frame_scrolled_obj.grid(row=1, column=0, sticky=tk.NSEW)

    btn_top: ttk.Button = ttk.Button(
        frm_toolbar,
        text="先頭へ (scroll_to_top)",
        command=partial(_on_scroll_top_click, fws_frame_scrolled_obj, log_callback),
    )
    btn_top.pack(side=tk.LEFT, padx=(0, 6))

    btn_bottom: ttk.Button = ttk.Button(
        frm_toolbar,
        text="末尾へ (scroll_to_bottom)",
        command=partial(_on_scroll_bottom_click, fws_frame_scrolled_obj, log_callback),
    )
    btn_bottom.pack(side=tk.LEFT)

    lbl_wide: ttk.Label = ttk.Label(
        fws_frame_scrolled_obj.content_frame,
        text="横スクロール確認用の幅広ラベル: " + ("■□" * 45),
    )
    lbl_wide.grid(row=0, column=0, pady=(4, 8), padx=6, sticky=tk.W)

    row_idx: int
    for row_idx in range(1, 26):
        lbl_row: ttk.Label = ttk.Label(
            fws_frame_scrolled_obj.content_frame,
            text=f"縦スクロール確認行 {row_idx:02d}: マウスホイールおよびスクロールバー動作を確認できます。",
        )
        lbl_row.grid(row=row_idx, column=0, pady=3, padx=6, sticky=tk.W)
