"""
Summary:
    fws_gui_wgt_paned_window 単体動作確認デモモジュール。
Description:
    FwsPanedWindow の初期サッシュ比率設定（0.35）、動的比率変更（0.50）、
    不正値入力時のスキップ（現在位置維持）、および現在サッシュ位置取得
    （get_sash_positions）を確認するデモUIを構築します。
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

from fws_lib.gui.widgets import fws_gui_wgt_paned_window
#endregion


#region Public Functions
def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsPanedWindow の単体動作確認ステージを構築します。
    Description:
        水平2ペインの FwsPanedWindow へ初期比率 0.35 を設定し、
        比率 0.50 適用・不正値スキップ確認・現在位置取得の各確認ボタンを配置します。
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
    frm_root.rowconfigure(1, weight=1)

    frm_toolbar: ttk.Frame = ttk.Frame(frm_root)
    frm_toolbar.grid(row=0, column=0, pady=(0, 8), sticky=tk.EW)

    fws_paned_window_obj: fws_gui_wgt_paned_window.FwsPanedWindow = (
        fws_gui_wgt_paned_window.FwsPanedWindow(frm_root, orient=tk.HORIZONTAL)
    )
    fws_paned_window_obj.grid(row=1, column=0, sticky=tk.NSEW)

    frm_left: ttk.Frame = ttk.Frame(fws_paned_window_obj, padding=10, style="Border.TFrame")
    ttk.Label(frm_left, text="左ペイン（初期比率 0.35）").pack(anchor=tk.W)

    frm_right: ttk.Frame = ttk.Frame(fws_paned_window_obj, padding=10, style="Border.TFrame")
    ttk.Label(frm_right, text="右ペイン（伸縮主体）").pack(anchor=tk.W)

    fws_paned_window_obj.add(frm_left, weight=0)
    fws_paned_window_obj.add(frm_right, weight=1)
    fws_paned_window_obj.set_sash_positions((0.35,))

    lbl_status: ttk.Label = ttk.Label(frm_root, text="現在サッシュ位置: 未取得")
    lbl_status.grid(row=2, column=0, pady=(8, 0), sticky=tk.W)

    btn_apply_50: ttk.Button = ttk.Button(
        frm_toolbar,
        text="比率 0.50 を適用",
        command=partial(
            _on_apply_ratio_click,
            fws_paned_window_obj,
            lbl_status,
            log_callback,
        ),
    )
    btn_apply_50.pack(side=tk.LEFT, padx=(0, 6))

    btn_fallback: ttk.Button = ttk.Button(
        frm_toolbar,
        text="不正値スキップ確認 (set_sash_positions)",
        command=partial(
            _on_apply_fallback_click,
            fws_paned_window_obj,
            lbl_status,
            log_callback,
        ),
    )
    btn_fallback.pack(side=tk.LEFT, padx=(0, 6))

    btn_get_pos: ttk.Button = ttk.Button(
        frm_toolbar,
        text="現在位置取得 (get_sash_positions)",
        command=partial(
            _on_get_positions_click,
            fws_paned_window_obj,
            lbl_status,
            log_callback,
        ),
    )
    btn_get_pos.pack(side=tk.LEFT)
#endregion


#region Private Functions
def _on_apply_ratio_click(
    fws_paned_window_obj: fws_gui_wgt_paned_window.FwsPanedWindow,
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        サッシュ比率 0.50 を即時適用し、結果位置を表示・ログ出力します。
    Description:
        set_sash_positions((0.5,)) を実行した直後のピクセル位置を確認します。
    Args:
        fws_paned_window_obj: fws_gui_wgt_paned_window.FwsPanedWindow - 対象ウィジェット。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_paned_window_obj.set_sash_positions((0.5,))
    positions: list[int] = fws_paned_window_obj.get_sash_positions()
    lbl_status.configure(text=f"現在サッシュ位置: {positions}（比率 0.50 適用後）")
    log_callback("FwsPanedWindow", f"set_sash_positions((0.5,)) -> {positions}")


def _on_apply_fallback_click(
    fws_paned_window_obj: fws_gui_wgt_paned_window.FwsPanedWindow,
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        不正値入力時に現在サッシュ位置を維持してスキップすることを確認します。
    Description:
        負数を含む不正リストを渡して set_sash_positions([-5]) を呼び出し、結果位置を表示します。
    Args:
        fws_paned_window_obj: fws_gui_wgt_paned_window.FwsPanedWindow - 対象ウィジェット。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_paned_window_obj.set_sash_positions([-5])
    positions: list[int] = fws_paned_window_obj.get_sash_positions()
    lbl_status.configure(text=f"現在サッシュ位置: {positions}（不正値スキップ後）")
    log_callback(
        "FwsPanedWindow",
        f"set_sash_positions([-5]) -> {positions}（現在位置維持）",
    )


def _on_get_positions_click(
    fws_paned_window_obj: fws_gui_wgt_paned_window.FwsPanedWindow,
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        現在サッシュ位置を取得してラベルとログへ出力します。
    Description:
        get_sash_positions() の戻り値を表示します。
    Args:
        fws_paned_window_obj: fws_gui_wgt_paned_window.FwsPanedWindow - 対象ウィジェット。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    positions: list[int] = fws_paned_window_obj.get_sash_positions()
    lbl_status.configure(text=f"現在サッシュ位置: {positions}")
    log_callback("FwsPanedWindow", f"get_sash_positions() -> {positions}")
#endregion
