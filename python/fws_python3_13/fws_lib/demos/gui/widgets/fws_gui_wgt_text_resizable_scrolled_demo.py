"""
Summary:
    fws_gui_wgt_text_resizable_scrolled 単体動作確認デモモジュール。
Description:
    FwsTextResizableScrolled の右下ドラッグリサイズグリップ・縦横スクロール・
    undo=True 編集操作を確認するデモUIを構築します。
Attachment:
    fws_apps/tkinter/fws_dev_preview/docs_fws_dev_preview/implementation_plan.md
Version:
    2.3.0.0
"""

from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.widgets import fws_gui_wgt_text_resizable_scrolled


def _on_insert_sample_click(
    fws_text_resizable_scrolled_obj: fws_gui_wgt_text_resizable_scrolled.FwsTextResizableScrolled,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        テキスト末尾へ確認用の1行を追記します。
    Description:
        insert() で末尾に行を追加して see() で末尾までスクロールし、ログへ記録します。
    Args:
        fws_text_resizable_scrolled_obj: fws_gui_wgt_text_resizable_scrolled.FwsTextResizableScrolled - 対象リサイズ可能テキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_text_resizable_scrolled_obj.insert(
        tk.END, "\n追記テスト行（Ctrl+Z で元に戻せます）"
    )
    fws_text_resizable_scrolled_obj.see(tk.END)
    log_callback("FwsTextResizableScrolled", "末尾へ1行追記しました")


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsTextResizableScrolled の単体動作確認ステージを構築します。
    Description:
        リサイズグリップ付きテキストウィジェットと行追記ボタンを配置し、
        縦横スクロール・リサイズ・undo=True 編集操作を確認できるデモUIを構築します。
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
    frm_toolbar.grid(row=0, column=0, pady=(0, 6), sticky=tk.EW)

    fws_text_resizable_scrolled_obj: fws_gui_wgt_text_resizable_scrolled.FwsTextResizableScrolled = (
        fws_gui_wgt_text_resizable_scrolled.FwsTextResizableScrolled(
            frm_root,
            width=520,
            height=190,
            min_width=220,
            min_height=90,
            undo=True,
        )
    )
    fws_text_resizable_scrolled_obj.grid(row=1, column=0, sticky=tk.NW)

    btn_append: ttk.Button = ttk.Button(
        frm_toolbar,
        text="テスト行を追記",
        command=partial(
            _on_insert_sample_click, fws_text_resizable_scrolled_obj, log_callback
        ),
    )
    btn_append.pack(side=tk.LEFT)

    sample_lines: str = "\n".join(
        [
            "FwsTextResizableScrolled 単体確認（undo=True / Ctrl+Z 対応）",
            "右下の ◢ グリップをドラッグするとサイズを自在に変更できます。",
            "横スクロール確認長文: ABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789_ABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789_END",
            *[
                f"サンプル行 {idx:02d}: 縦横スクロールおよびリサイズ動作を確認できます。"
                for idx in range(4, 16)
            ],
        ]
    )
    fws_text_resizable_scrolled_obj.insert("1.0", sample_lines)
    fws_text_resizable_scrolled_obj.edit_reset()
