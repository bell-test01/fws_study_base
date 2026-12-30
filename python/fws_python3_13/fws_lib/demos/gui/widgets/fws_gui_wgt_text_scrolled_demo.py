"""
Summary:
    fws_gui_wgt_text_scrolled 単体動作確認デモモジュール。
Description:
    FwsTextScrolled の縦横スクロールバー連動、insert / delete / get / see /
    configure(wrap=...)、undo=True 編集操作、および動的再生成による現在テーマの
    自動適用を確認するデモUIを構築します。
Attachment:
    なし
Version:
    1.0.0.0
"""

#region imports
from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.utils import fws_gui_util_style
from fws_lib.gui.widgets import fws_gui_wgt_text_scrolled
#endregion


#region Public Functions
def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsTextScrolled の単体動作確認ステージを構築します。
    Description:
        スクロール付きテキスト本体および追記・折り返し切替・取得・クリア・
        動的再生成（テーマ反映確認）操作ボタンを配置したデモUIを構築します。
    Args:
        parent: ttk.Frame - デモウィジェット配置先の親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    Example:
        build_demo(frm_stage, log_callback)
        # -> None (デモUIを指定フレーム内へ構築)
    """
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)

    frm_root: ttk.Frame = ttk.Frame(parent)
    frm_root.grid(row=0, column=0, sticky=tk.NSEW)
    frm_root.columnconfigure(0, weight=1)
    frm_root.rowconfigure(1, weight=1)

    frm_toolbar: ttk.Frame = ttk.Frame(frm_root)
    frm_toolbar.grid(row=0, column=0, pady=(0, 6), sticky=tk.EW)

    frm_text_host: ttk.Frame = ttk.Frame(frm_root)
    frm_text_host.grid(row=1, column=0, sticky=tk.NSEW)
    frm_text_host.columnconfigure(0, weight=1)
    frm_text_host.rowconfigure(0, weight=1)

    # 動的再生成後も各ボタンが最新インスタンスを参照できるよう辞書で保持する
    text_holder: dict[str, fws_gui_wgt_text_scrolled.FwsTextScrolled] = {
        "current": _create_text_scrolled(frm_text_host)
    }

    btn_append: ttk.Button = ttk.Button(
        frm_toolbar,
        text="行を追記 (insert/see)",
        command=partial(_on_append_line_click, text_holder, log_callback),
    )
    btn_append.pack(side=tk.LEFT, padx=(0, 6))

    btn_wrap: ttk.Button = ttk.Button(
        frm_toolbar,
        text="折り返し切替 (wrap)",
        command=partial(_on_toggle_wrap_click, text_holder, log_callback),
    )
    btn_wrap.pack(side=tk.LEFT, padx=(0, 6))

    btn_inspect: ttk.Button = ttk.Button(
        frm_toolbar,
        text="文字数取得 (get)",
        command=partial(_on_inspect_text_click, text_holder, log_callback),
    )
    btn_inspect.pack(side=tk.LEFT, padx=(0, 6))

    btn_clear: ttk.Button = ttk.Button(
        frm_toolbar,
        text="クリア (delete)",
        command=partial(_on_clear_click, text_holder, log_callback),
    )
    btn_clear.pack(side=tk.LEFT, padx=(0, 6))

    btn_recreate: ttk.Button = ttk.Button(
        frm_toolbar,
        text="動的再生成 (テーマ反映確認)",
        command=partial(_on_recreate_click, frm_text_host, text_holder, log_callback),
    )
    btn_recreate.pack(side=tk.LEFT)
#endregion


#region Private Functions
def _create_text_scrolled(
    frm_text_host: ttk.Frame,
) -> fws_gui_wgt_text_scrolled.FwsTextScrolled:
    """
    Summary:
        FwsTextScrolled を生成・配置し、初期サンプル行を投入します。
    Description:
        ホストフレーム内へ FwsTextScrolled を生成して配置し、確認用サンプル行の投入および
        Undo 履歴のリセットを行います。テーマ適用は FwsTextScrolled 内部の自動処理に委ねます。
    Args:
        frm_text_host: ttk.Frame - FwsTextScrolled を配置する親フレーム。
    Returns:
        fws_gui_wgt_text_scrolled.FwsTextScrolled - 生成・初期化済みのインスタンス。
    """
    fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled = (
        fws_gui_wgt_text_scrolled.FwsTextScrolled(
            frm_text_host,
            height=10,
            width=60,
            font=("Consolas", 9),
            undo=True,
            wrap=tk.NONE,
        )
    )
    fws_text_scrolled_obj.grid(row=0, column=0, sticky=tk.NSEW)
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
    return fws_text_scrolled_obj


def _on_append_line_click(
    text_holder: dict[str, fws_gui_wgt_text_scrolled.FwsTextScrolled],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        テキスト末尾へ確認用行を追記し、see() で末尾までスクロールします。
    Description:
        最新インスタンスに対して insert() と see() を実行してフォーカスを当て、操作内容をログへ記録します。
    Args:
        text_holder: dict[str, fws_gui_wgt_text_scrolled.FwsTextScrolled] - 現在のウィジェット保持辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled = text_holder[
        "current"
    ]
    fws_text_scrolled_obj.insert(
        tk.END, "\n追記テスト行（Ctrl+Z で元に戻せます）"
    )
    fws_text_scrolled_obj.see(tk.END)
    fws_text_scrolled_obj.focus_set()
    log_callback("FwsTextScrolled", "insert() / see() で末尾へ1行追記しました")


def _on_toggle_wrap_click(
    text_holder: dict[str, fws_gui_wgt_text_scrolled.FwsTextScrolled],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        テキストの折り返し設定（tk.NONE <-> tk.CHAR）を切り替えます。
    Description:
        最新インスタンスの cget("wrap") で現在設定を取得して反転し、configure() で反映します。
    Args:
        text_holder: dict[str, fws_gui_wgt_text_scrolled.FwsTextScrolled] - 現在のウィジェット保持辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled = text_holder[
        "current"
    ]
    current_wrap: str = str(fws_text_scrolled_obj.cget("wrap"))
    next_wrap: str = tk.CHAR if current_wrap == tk.NONE else tk.NONE
    fws_text_scrolled_obj.configure(wrap=next_wrap)
    log_callback("FwsTextScrolled", f"configure(wrap='{next_wrap}') に切り替えました")


def _on_inspect_text_click(
    text_holder: dict[str, fws_gui_wgt_text_scrolled.FwsTextScrolled],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        get() で現在テキストを取得して行数と文字数をログ記録します。
    Description:
        最新インスタンスから末尾改行を除いたテキスト本文を取得し、行数および文字数をカウントして出力します。
    Args:
        text_holder: dict[str, fws_gui_wgt_text_scrolled.FwsTextScrolled] - 現在のウィジェット保持辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled = text_holder[
        "current"
    ]
    content: str = str(fws_text_scrolled_obj.get("1.0", "end-1c"))
    line_count: int = len(content.splitlines())
    log_callback(
        "FwsTextScrolled",
        f"get(): {line_count} 行 / {len(content)} 文字",
    )


def _on_clear_click(
    text_holder: dict[str, fws_gui_wgt_text_scrolled.FwsTextScrolled],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        delete() でテキスト領域の内容を全削除します。
    Description:
        最新インスタンスの全テキストを消去してフォーカスを戻し、実行ログを記録します。
    Args:
        text_holder: dict[str, fws_gui_wgt_text_scrolled.FwsTextScrolled] - 現在のウィジェット保持辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled = text_holder[
        "current"
    ]
    fws_text_scrolled_obj.delete("1.0", tk.END)
    fws_text_scrolled_obj.focus_set()
    log_callback("FwsTextScrolled", "delete('1.0', tk.END) 実行")


def _on_recreate_click(
    frm_text_host: ttk.Frame,
    text_holder: dict[str, fws_gui_wgt_text_scrolled.FwsTextScrolled],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsTextScrolled を破棄して再生成し、自動適用されたテーマ配色をログ出力します。
    Description:
        既存インスタンスを destroy() して新規生成し、サンプル行を投入した上で
        現在のダークモード状態・背景色・文字色をログへ記録します。
    Args:
        frm_text_host: ttk.Frame - FwsTextScrolled を配置する親フレーム。
        text_holder: dict[str, fws_gui_wgt_text_scrolled.FwsTextScrolled] - 現在のウィジェット保持辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    text_holder["current"].destroy()
    fws_text_scrolled_obj: fws_gui_wgt_text_scrolled.FwsTextScrolled = (
        _create_text_scrolled(frm_text_host)
    )
    text_holder["current"] = fws_text_scrolled_obj
    is_dark: bool = fws_gui_util_style.is_dark_mode()
    bg_color: str = str(fws_text_scrolled_obj.text_widget.cget("background"))
    fg_color: str = str(fws_text_scrolled_obj.text_widget.cget("foreground"))
    log_callback(
        "FwsTextScrolled",
        f"動的再生成完了: is_dark_mode={is_dark}, background={bg_color}, foreground={fg_color}",
    )
#endregion
