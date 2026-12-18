"""
Summary:
    fws_gui_wgt_text_scrolled 単体動作確認デモモジュール。
Description:
    FwsTextScrolled の縦横スクロールバー連動、insert / delete / get / see /
    configure(wrap=...) および undo=True 編集操作を確認するデモUIを構築します。
Attachment:
    なし
Version:
    2.3.0.0
"""

from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled


def _on_append_line_click(
    fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        テキスト末尾へ確認用行を追記し、see() で末尾までスクロールします。
    Description:
        insert() と see() を実行してフォーカスを当て、操作内容をログへ記録します。
    Args:
        fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled - 対象スクロール付きテキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_text_scrolled_obj.insert(
        tk.END, "\n追記テスト行（Ctrl+Z で元に戻せます）"
    )
    fws_text_scrolled_obj.see(tk.END)
    fws_text_scrolled_obj.focus_set()
    log_callback("FwsTextScrolled", "insert() / see() で末尾へ1行追記しました")


def _on_toggle_wrap_click(
    fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        テキストの折り返し設定（tk.NONE <-> tk.CHAR）を切り替えます。
    Description:
        cget("wrap") で現在設定を取得して反転し、configure() で反映します。
    Args:
        fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled - 対象スクロール付きテキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    current_wrap: str = str(fws_text_scrolled_obj.cget("wrap"))
    next_wrap: str = tk.CHAR if current_wrap == tk.NONE else tk.NONE
    fws_text_scrolled_obj.configure(wrap=next_wrap)
    log_callback("FwsTextScrolled", f"configure(wrap='{next_wrap}') に切替ました")


def _on_inspect_text_click(
    fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        get() で現在テキストを取得して行数と文字数をログ記録します。
    Description:
        末尾改行を除いたテキスト本文を取得し、行数および文字数をカウントして出力します。
    Args:
        fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled - 対象スクロール付きテキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    content: str = str(fws_text_scrolled_obj.get("1.0", "end-1c"))
    line_count: int = len(content.splitlines()) if content else 0
    log_callback(
        "FwsTextScrolled",
        f"get(): {line_count} 行 / {len(content)} 文字",
    )


def _on_clear_click(
    fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        delete() でテキスト領域の内容を全削除します。
    Description:
        全テキストを消去してフォーカスを戻し、実行ログを記録します。
    Args:
        fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled - 対象スクロール付きテキストウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_text_scrolled_obj.delete("1.0", tk.END)
    fws_text_scrolled_obj.focus_set()
    log_callback("FwsTextScrolled", "delete('1.0', tk.END) 実行")


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsTextScrolled の単体動作確認ステージを構築します。
    Description:
        スクロール付きテキスト本体および追記・折り返し切替・取得・クリア操作ボタンを配置したデモUIを構築します。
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

    fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled = (
        fws_gui_wgt_text_scrolled.FwsTextScrolled(
            frm_root,
            height=10,
            width=60,
            font=("Consolas", 9),
            undo=True,
            wrap=tk.NONE,
        )
    )
    fws_text_scrolled_obj.grid(row=1, column=0, sticky=tk.NSEW)

    btn_append: ttk.Button = ttk.Button(
        frm_toolbar,
        text="行を追記 (insert/see)",
        command=partial(_on_append_line_click, fws_text_scrolled_obj, log_callback),
    )
    btn_append.pack(side=tk.LEFT, padx=(0, 6))

    btn_wrap: ttk.Button = ttk.Button(
        frm_toolbar,
        text="折り返し切替 (wrap)",
        command=partial(_on_toggle_wrap_click, fws_text_scrolled_obj, log_callback),
    )
    btn_wrap.pack(side=tk.LEFT, padx=(0, 6))

    btn_inspect: ttk.Button = ttk.Button(
        frm_toolbar,
        text="文字数取得 (get)",
        command=partial(_on_inspect_text_click, fws_text_scrolled_obj, log_callback),
    )
    btn_inspect.pack(side=tk.LEFT, padx=(0, 6))

    btn_clear: ttk.Button = ttk.Button(
        frm_toolbar,
        text="クリア (delete)",
        command=partial(_on_clear_click, fws_text_scrolled_obj, log_callback),
    )
    btn_clear.pack(side=tk.LEFT)

    sample_lines: str = "\n".join(
        [
            "FwsTextScrolled 単体動作確認（縦横スクロールバー・undo=True 対応）",
            "横スクロール確認用の長い行: ABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789_ABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789_END",
            *[
                f"サンプル行 {idx:02d}: 縦スクロールおよび編集操作（Ctrl+Z / Ctrl+Y）を確認できます。"
                for idx in range(3, 21)
            ],
        ]
    )
    fws_text_scrolled_obj.insert("1.0", sample_lines)
    fws_text_scrolled_obj.text_widget.edit_reset()
