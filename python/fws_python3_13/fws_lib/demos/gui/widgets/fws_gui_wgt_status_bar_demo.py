"""
Summary:
    fws_gui_wgt_status_bar 単体動作確認デモモジュール。
Description:
    通常（INFO）・警告（WARNING）・エラー（ERROR）・クリアの各ボタン操作により、
    FwsStatusBar の表示文言とレベル別配色切替を確認できるデモUIを構築します。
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

from fws_lib.gui.widgets import fws_gui_wgt_status_bar
#endregion

#region Public Functions
def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_gui_wgt_status_bar の単体動作確認ステージを構築します。
    Description:
        グローバルテーマや親ウィンドウを変更せず、ステージ内に配置した
        FwsStatusBar の各レベル表示・クリア操作を確認できるボタン群を作成します。
    Args:
        parent: ttk.Frame - デモウィジェット配置先の親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    Example:
        build_demo(frm_stage, log_callback)
        # -> None（デモUIを指定フレーム内へ構築）
    """
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)

    frm_root: ttk.Frame = ttk.Frame(parent)
    frm_root.grid(row=0, column=0, sticky=tk.NSEW)
    frm_root.columnconfigure(0, weight=1)

    fws_status_bar_obj: fws_gui_wgt_status_bar.FwsStatusBar = fws_gui_wgt_status_bar.FwsStatusBar(
        frm_root,
        initial_text="待機中",
    )
    fws_status_bar_obj.grid(row=0, column=0, pady=(0, 8), sticky=tk.EW)

    frm_buttons: ttk.Frame = ttk.Frame(frm_root)
    frm_buttons.grid(row=1, column=0, sticky=tk.W)

    btn_info: ttk.Button = ttk.Button(
        frm_buttons,
        text="通常 (INFO)",
        command=partial(
            _on_set_message_click,
            fws_status_bar_obj,
            "通常メッセージ（INFO）の表示テストです。",
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.INFO,
            log_callback,
        ),
    )
    btn_info.pack(side=tk.LEFT, padx=(0, 6))

    btn_warning: ttk.Button = ttk.Button(
        frm_buttons,
        text="警告 (WARNING)",
        command=partial(
            _on_set_message_click,
            fws_status_bar_obj,
            "警告メッセージ（WARNING）の表示テストです。",
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.WARNING,
            log_callback,
        ),
    )
    btn_warning.pack(side=tk.LEFT, padx=(0, 6))

    btn_error: ttk.Button = ttk.Button(
        frm_buttons,
        text="エラー (ERROR)",
        command=partial(
            _on_set_message_click,
            fws_status_bar_obj,
            "エラーメッセージ（ERROR）の表示テストです。",
            fws_gui_wgt_status_bar.FwsStatusLevelEnum.ERROR,
            log_callback,
        ),
    )
    btn_error.pack(side=tk.LEFT, padx=(0, 6))

    btn_clear: ttk.Button = ttk.Button(
        frm_buttons,
        text="クリア",
        command=partial(_on_clear_click, fws_status_bar_obj, log_callback),
    )
    btn_clear.pack(side=tk.LEFT)
#endregion

#region Private Functions
def _on_set_message_click(
    fws_status_bar_obj: fws_gui_wgt_status_bar.FwsStatusBar,
    text: str,
    level: fws_gui_wgt_status_bar.FwsStatusLevelEnum,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        指定メッセージおよび重要度レベルをステータスバーへ反映します。
    Description:
        FwsStatusBar.set_message を実行し、適用内容をログへ通知します。
    Args:
        fws_status_bar_obj: fws_gui_wgt_status_bar.FwsStatusBar - 操作対象のステータスバー。
        text: str - 表示するメッセージ文字列。
        level: fws_gui_wgt_status_bar.FwsStatusLevelEnum - 表示重要度レベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_status_bar_obj.set_message(text, level)
    log_callback(
        "fws_gui_wgt_status_bar",
        f"set_message(level={fws_status_bar_obj.get_level()}) 実行: {fws_status_bar_obj.get_message()}",
    )


def _on_clear_click(
    fws_status_bar_obj: fws_gui_wgt_status_bar.FwsStatusBar,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        ステータスバーの表示内容をクリアします。
    Description:
        FwsStatusBar.clear を実行し、クリア後の状態をログへ通知します。
    Args:
        fws_status_bar_obj: fws_gui_wgt_status_bar.FwsStatusBar - 操作対象のステータスバー。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_status_bar_obj.clear()
    log_callback(
        "fws_gui_wgt_status_bar",
        f"clear() 実行: level={fws_status_bar_obj.get_level()}, message='{fws_status_bar_obj.get_message()}'",
    )
#endregion
