"""
Summary:
    fws_gui_wgt_resize_grip 単体動作確認デモモジュール。
Description:
    FwsResizeGrip を対象 tk.Text の下部に配置し、ステージ内でのドラッグによる
    行数リサイズ効果（min_lines〜max_lines）および状態通知を安全に確認するデモUIを構築します。
Attachment:
    なし
Version:
    2.3.0.0
"""

from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.widgets import fws_gui_wgt_resize_grip

_INITIAL_HEIGHT: int = 5
_MIN_LINES: int = 3
_MAX_LINES: int = 16


def _update_height_label(txt_target: tk.Text, lbl_height: ttk.Label) -> int:
    """
    Summary:
        対象ウィジェットの現在行数を取得し、表示ラベルを更新して返却します。
    Description:
        tk.Text の cget("height") を取得して行数ラベルを更新し、取得した整数値を返却します。
    Args:
        txt_target: tk.Text - リサイズ対象のテキストウィジェット。
        lbl_height: ttk.Label - 現在行数表示ラベル。
    Returns:
        int - 現在の高さ（行数）。
    """
    current_height: int = int(txt_target.cget("height"))
    lbl_height.configure(
        text=f"現在の高さ: {current_height} 行 (許容範囲: {_MIN_LINES}〜{_MAX_LINES} 行)"
    )
    return current_height


def _on_grip_drag(
    txt_target: tk.Text,
    lbl_height: ttk.Label,
    _event: tk.Event | None = None,
) -> None:
    """
    Summary:
        ドラッグ中の高さ変化をラベルへリアルタイム反映します。
    Description:
        グリップドラッグイベント発生ごとに現在行数を読み取ってラベル表示を更新します。
    Args:
        txt_target: tk.Text - リサイズ対象のテキストウィジェット。
        lbl_height: ttk.Label - 現在行数表示ラベル。
        _event: tk.Event | None - Tkinter マウスドラッグイベントオブジェクト（省略可）。
    Returns:
        None - 戻り値なし。
    """
    _update_height_label(txt_target, lbl_height)


def _on_grip_release(
    txt_target: tk.Text,
    lbl_height: ttk.Label,
    log_callback: Callable[[str, str], None],
    _event: tk.Event | None = None,
) -> None:
    """
    Summary:
        ドラッグ終了時の確定行数をログへ記録します。
    Description:
        マウスボタン解放時に現在行数を更新し、確定した高さをイベントログへ記録します。
    Args:
        txt_target: tk.Text - リサイズ対象のテキストウィジェット。
        lbl_height: ttk.Label - 現在行数表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        _event: tk.Event | None - Tkinter ボタン解放イベントオブジェクト（省略可）。
    Returns:
        None - 戻り値なし。
    """
    current_height: int = _update_height_label(txt_target, lbl_height)
    log_callback("FwsResizeGrip", f"リサイズ完了: height={current_height} 行")


def _on_reset_height_click(
    txt_target: tk.Text,
    lbl_height: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        対象ウィジェットの高さを初期行数へ戻します。
    Description:
        tk.Text の高さを初期値へ再設定し、行数表示ラベルとログを更新します。
    Args:
        txt_target: tk.Text - リサイズ対象のテキストウィジェット。
        lbl_height: ttk.Label - 現在行数表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    txt_target.configure(height=_INITIAL_HEIGHT)
    _update_height_label(txt_target, lbl_height)
    log_callback("FwsResizeGrip", f"高さを初期値 ({_INITIAL_HEIGHT} 行) にリセットしました")


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsResizeGrip のステージ内単体動作確認ステージを構築します。
    Description:
        ステージ内の LabelFrame に配置した tk.Text の下部に FwsResizeGrip を接続し、
        ドラッグによる行数伸縮とリセット操作を安全に確認できるデモUIを構築します。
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

    frm_toolbar: ttk.Frame = ttk.Frame(frm_root)
    frm_toolbar.grid(row=0, column=0, pady=(0, 6), sticky=tk.EW)

    lbl_height: ttk.Label = ttk.Label(frm_toolbar, text="")
    lbl_height.pack(side=tk.RIGHT)

    frm_stage_box: ttk.LabelFrame = ttk.LabelFrame(
        frm_root,
        text="ステージ内リサイズ確認領域（メインウィンドウサイズは変更しません）",
        padding=8,
    )
    frm_stage_box.grid(row=1, column=0, sticky=tk.EW)
    frm_stage_box.columnconfigure(0, weight=1)

    txt_target: tk.Text = tk.Text(
        frm_stage_box,
        height=_INITIAL_HEIGHT,
        font=("Consolas", 9),
        undo=True,
    )
    txt_target.grid(row=0, column=0, sticky=tk.EW)
    sample_lines: str = "\n".join(
        [
            "FwsResizeGrip 動作確認用テキストエリア",
            "下の水平セパレータ（カーソルが上下矢印に変化する領域）を上下にドラッグしてください。",
            *[f"確認用サンプル行 {idx:02d}" for idx in range(3, 18)],
        ]
    )
    txt_target.insert("1.0", sample_lines)
    txt_target.edit_reset()

    fws_resize_grip_obj: fws_gui_wgt_resize_grip.FwsResizeGrip = (
        fws_gui_wgt_resize_grip.FwsResizeGrip(
            frm_stage_box,
            target_widget=txt_target,
            min_lines=_MIN_LINES,
            max_lines=_MAX_LINES,
            line_height_px=18,
        )
    )
    fws_resize_grip_obj.grid(row=1, column=0, pady=(2, 0), sticky=tk.EW)

    fws_resize_grip_obj.bind(
        "<B1-Motion>",
        partial(_on_grip_drag, txt_target, lbl_height),
        add="+",
    )
    fws_resize_grip_obj.sep_grip.bind(
        "<B1-Motion>",
        partial(_on_grip_drag, txt_target, lbl_height),
        add="+",
    )
    fws_resize_grip_obj.bind(
        "<ButtonRelease-1>",
        partial(_on_grip_release, txt_target, lbl_height, log_callback),
        add="+",
    )
    fws_resize_grip_obj.sep_grip.bind(
        "<ButtonRelease-1>",
        partial(_on_grip_release, txt_target, lbl_height, log_callback),
        add="+",
    )

    btn_reset: ttk.Button = ttk.Button(
        frm_toolbar,
        text="高さをリセット",
        command=partial(_on_reset_height_click, txt_target, lbl_height, log_callback),
    )
    btn_reset.pack(side=tk.LEFT)

    _update_height_label(txt_target, lbl_height)
