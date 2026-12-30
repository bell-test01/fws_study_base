"""
Summary:
    fws_gui_wgt_window_control_bar 単体動作確認デモモジュール。
Description:
    本体メインウィンドウを保護するため、ボタン押下で開く専用の検証用 Toplevel に
    FwsWindowControlBar を配置し、最前面固定・透過度設定・ダークモード切替・文字サイズ設定・
    上端の1px線バー（ホバー時の色変化なし）へマウスを乗せている間だけ不透明（100%）に一時復帰し
    下のスライダー操作行では透過度がそのまま反映される挙動・状態取得を安全に確認できるデモUIを構築します。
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
from typing import Any

from fws_lib.gui.utils import fws_gui_util_window
from fws_lib.gui.widgets import fws_gui_wgt_window_control_bar
#endregion

#region Public Functions
def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_gui_wgt_window_control_bar の単体動作確認ステージを構築します。
    Description:
        本体メインウィンドウを変更せず、ボタン押下で起動する専用 Toplevel の上部に
        FwsWindowControlBar を配置し、公開メソッドの動作を確認できるデモUIを作成します。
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

    lbl_guide: ttk.Label = ttk.Label(
        frm_root,
        text=(
            "本体メインウィンドウを保護するため、FwsWindowControlBar はボタンで開く専用 Toplevel 上で検証します。"
        ),
    )
    lbl_guide.grid(row=0, column=0, pady=(0, 8), sticky=tk.W)

    frm_buttons: ttk.Frame = ttk.Frame(frm_root)
    frm_buttons.grid(row=1, column=0, pady=(0, 8), sticky=tk.W)

    lbl_status: ttk.Label = ttk.Label(frm_root, text="テストウィンドウ状態: 未起動")
    lbl_status.grid(row=2, column=0, sticky=tk.W)

    demo_state: dict[str, Any] = {"win_test": None, "bar": None}

    btn_open: ttk.Button = ttk.Button(
        frm_buttons,
        text="テスト用 Toplevel を開く",
        command=partial(_on_open_test_window_click, frm_root, demo_state, lbl_status, log_callback),
    )
    btn_open.pack(side=tk.LEFT, padx=(0, 6))

    btn_alpha_50: ttk.Button = ttk.Button(
        frm_buttons,
        text="透過度を 50% に設定",
        command=partial(_on_set_alpha_click, 0.5, demo_state, lbl_status, log_callback),
    )
    btn_alpha_50.pack(side=tk.LEFT, padx=(0, 6))

    btn_toggle_topmost: ttk.Button = ttk.Button(
        frm_buttons,
        text="最前面を切替",
        command=partial(_on_toggle_topmost_click, demo_state, lbl_status, log_callback),
    )
    btn_toggle_topmost.pack(side=tk.LEFT, padx=(0, 6))

    btn_toggle_dark_mode: ttk.Button = ttk.Button(
        frm_buttons,
        text="ダークモードを切替",
        command=partial(_on_toggle_dark_mode_click, demo_state, lbl_status, log_callback),
    )
    btn_toggle_dark_mode.pack(side=tk.LEFT, padx=(0, 6))

    btn_font_size_12: ttk.Button = ttk.Button(
        frm_buttons,
        text="文字サイズを 12 に設定",
        command=partial(_on_set_font_size_click, 12, demo_state, lbl_status, log_callback),
    )
    btn_font_size_12.pack(side=tk.LEFT, padx=(0, 6))

    btn_set_state: ttk.Button = ttk.Button(
        frm_buttons,
        text="一括設定 (set_state)",
        command=partial(_on_set_state_click, demo_state, lbl_status, log_callback),
    )
    btn_set_state.pack(side=tk.LEFT, padx=(0, 6))

    btn_get_state: ttk.Button = ttk.Button(
        frm_buttons,
        text="現在状態を取得",
        command=partial(_on_get_state_click, demo_state, lbl_status, log_callback),
    )
    btn_get_state.pack(side=tk.LEFT)
#endregion

#region Private Functions
def _get_active_control_bar(
    demo_state: dict[str, Any],
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> fws_gui_wgt_window_control_bar.FwsWindowControlBar | None:
    """
    Summary:
        起動中テストウィンドウに配置された制御バーを取得します。
    Description:
        テストウィンドウまたは制御バーが未起動・破棄済みの場合は状態ラベルとログで案内し、
        None を返却します。
    Args:
        demo_state: dict[str, Any] - テストウィンドウと制御バー参照を保持する辞書。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        fws_gui_wgt_window_control_bar.FwsWindowControlBar | None - 有効な制御バー。未起動時は None。
    """
    win_test: tk.Toplevel | None = demo_state.get("win_test")
    fws_window_control_bar_obj: fws_gui_wgt_window_control_bar.FwsWindowControlBar | None = demo_state.get("bar")
    if (
        win_test is None
        or not win_test.winfo_exists()
        or fws_window_control_bar_obj is None
        or not fws_window_control_bar_obj.winfo_exists()
    ):
        demo_state["win_test"] = None
        demo_state["bar"] = None
        if lbl_status.winfo_exists():
            lbl_status.configure(text="テストウィンドウ状態: 未起動（先に Toplevel を開いてください）")
        log_callback(
            "fws_gui_wgt_window_control_bar",
            "先に「テスト用 Toplevel を開く」ボタンを押して対象ウィンドウを起動してください",
        )
        return None
    return fws_window_control_bar_obj


def _on_test_window_destroy(
    demo_state: dict[str, Any],
    lbl_status: ttk.Label,
    win_test: tk.Toplevel,
    event: tk.Event,
) -> None:
    """
    Summary:
        テスト用 Toplevel 破棄時に参照状態と表示ラベルをリセットします。
    Description:
        破棄対象がテストウィンドウ自身の場合に状態辞書をクリアし、ラベルを未起動へ戻します。
    Args:
        demo_state: dict[str, Any] - テストウィンドウと制御バー参照を保持する辞書。
        lbl_status: ttk.Label - 状態表示ラベル。
        win_test: tk.Toplevel - 監視対象のテスト用ウィンドウ。
        event: tk.Event - Tkinter Destroy イベントオブジェクト。
    Returns:
        None - 戻り値なし。
    """
    if event.widget is win_test:
        demo_state["win_test"] = None
        demo_state["bar"] = None
        if lbl_status.winfo_exists():
            lbl_status.configure(text="テストウィンドウ状態: 未起動")


def _on_close_test_window_click(win_test: tk.Toplevel) -> None:
    """
    Summary:
        テスト用 Toplevel を破棄します。
    Description:
        子ウィンドウ内の閉じるボタン押下時に destroy() を実行します。
    Args:
        win_test: tk.Toplevel - 閉じる対象のテスト用ウィンドウ。
    Returns:
        None - 戻り値なし。
    """
    win_test.destroy()


def _on_open_test_window_click(
    parent_frame: ttk.Frame,
    demo_state: dict[str, Any],
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsWindowControlBar を配置した検証用 Toplevel を開きます。
    Description:
        既存ウィンドウが生存中なら前面表示し、未起動時は新規作成して上部に制御バーを配置します。
    Args:
        parent_frame: ttk.Frame - デモルートフレーム。
        demo_state: dict[str, Any] - テストウィンドウと制御バー参照を保持する辞書。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    existing: tk.Toplevel | None = demo_state.get("win_test")
    if existing is not None and existing.winfo_exists():
        fws_gui_util_window.bring_to_front(existing)
        log_callback("fws_gui_wgt_window_control_bar", "既存のテストウィンドウを前面表示しました")
        return

    parent_top: tk.Misc = parent_frame.winfo_toplevel()
    win_test: tk.Toplevel = tk.Toplevel(parent_top)
    win_test.title("FwsWindowControlBar 検証用 Toplevel")
    fws_gui_util_window.setup_child_window(
        win_test, parent_frame, "640x230", default_width=640, default_height=230
    )
    fws_gui_util_window.bind_escape_to_close(win_test)

    fws_window_control_bar_obj: fws_gui_wgt_window_control_bar.FwsWindowControlBar = (
        fws_gui_wgt_window_control_bar.FwsWindowControlBar(win_test)
    )
    fws_window_control_bar_obj.pack(side=tk.TOP, fill=tk.X, padx=6, pady=(6, 0))

    demo_state["win_test"] = win_test
    demo_state["bar"] = fws_window_control_bar_obj
    lbl_status.configure(text="テストウィンドウ状態: 起動中（Escキーでも閉じられます）")
    win_test.bind(
        "<Destroy>",
        partial(_on_test_window_destroy, demo_state, lbl_status, win_test),
        add="+",
    )

    frm_body: ttk.Frame = ttk.Frame(win_test, padding=14)
    frm_body.pack(fill=tk.BOTH, expand=True)

    lbl_msg: ttk.Label = ttk.Label(
        frm_body,
        text=(
            "上端の1px線バー（ホバー時の色変化なし）へマウスを乗せている間だけ\n"
            "不透明（100%）に一時復帰し、下のスライダー操作行では透過度がそのまま反映されます。\n"
            "（最前面固定・透過度・ダークモード・文字サイズを調整できます）"
        ),
        justify=tk.LEFT,
    )
    lbl_msg.pack(anchor=tk.W, pady=(0, 12))

    btn_close: ttk.Button = ttk.Button(
        frm_body,
        text="閉じる",
        command=partial(_on_close_test_window_click, win_test),
    )
    btn_close.pack(anchor=tk.E)

    log_callback(
        "fws_gui_wgt_window_control_bar",
        "FwsWindowControlBar を配置したテスト用 Toplevel を起動しました",
    )


def _on_set_alpha_click(
    alpha: float,
    demo_state: dict[str, Any],
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        検証用制御バーの透過度を設定します。
    Description:
        起動中の制御バーに対して set_alpha を呼び出し、状態ラベルとログを更新します。
    Args:
        alpha: float - 設定する透過度。
        demo_state: dict[str, Any] - テストウィンドウと制御バー参照を保持する辞書。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_window_control_bar_obj: fws_gui_wgt_window_control_bar.FwsWindowControlBar | None = (
        _get_active_control_bar(demo_state, lbl_status, log_callback)
    )
    if fws_window_control_bar_obj is None:
        return
    fws_window_control_bar_obj.set_alpha(alpha)
    is_dark_mode: bool = fws_window_control_bar_obj.get_dark_mode()
    font_size: int = fws_window_control_bar_obj.get_font_size()
    lbl_status.configure(
        text=(
            f"テストウィンドウ状態: topmost={fws_window_control_bar_obj.get_topmost()}, "
            f"alpha={round(fws_window_control_bar_obj.get_alpha() * 100)}%, "
            f"dark_mode={is_dark_mode}, font_size={font_size}"
        )
    )
    log_callback(
        "fws_gui_wgt_window_control_bar",
        f"set_alpha({alpha}) 実行（dark_mode={is_dark_mode}, font_size={font_size}）",
    )


def _on_toggle_topmost_click(
    demo_state: dict[str, Any],
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        検証用制御バーの最前面固定状態を反転します。
    Description:
        起動中の制御バーに対して get_topmost / set_topmost を呼び出し、状態ラベルとログを更新します。
    Args:
        demo_state: dict[str, Any] - テストウィンドウと制御バー参照を保持する辞書。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_window_control_bar_obj: fws_gui_wgt_window_control_bar.FwsWindowControlBar | None = (
        _get_active_control_bar(demo_state, lbl_status, log_callback)
    )
    if fws_window_control_bar_obj is None:
        return
    next_topmost: bool = not fws_window_control_bar_obj.get_topmost()
    fws_window_control_bar_obj.set_topmost(next_topmost)
    is_dark_mode: bool = fws_window_control_bar_obj.get_dark_mode()
    font_size: int = fws_window_control_bar_obj.get_font_size()
    lbl_status.configure(
        text=(
            f"テストウィンドウ状態: topmost={fws_window_control_bar_obj.get_topmost()}, "
            f"alpha={round(fws_window_control_bar_obj.get_alpha() * 100)}%, "
            f"dark_mode={is_dark_mode}, font_size={font_size}"
        )
    )
    log_callback(
        "fws_gui_wgt_window_control_bar",
        f"set_topmost({next_topmost}) 実行（dark_mode={is_dark_mode}, font_size={font_size}）",
    )


def _on_toggle_dark_mode_click(
    demo_state: dict[str, Any],
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        検証用制御バーのダークモード状態を反転します。
    Description:
        起動中の制御バーに対して get_dark_mode / set_dark_mode を呼び出し、状態ラベルとログを更新します。
    Args:
        demo_state: dict[str, Any] - テストウィンドウと制御バー参照を保持する辞書。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_window_control_bar_obj: fws_gui_wgt_window_control_bar.FwsWindowControlBar | None = (
        _get_active_control_bar(demo_state, lbl_status, log_callback)
    )
    if fws_window_control_bar_obj is None:
        return
    next_dark_mode: bool = not fws_window_control_bar_obj.get_dark_mode()
    fws_window_control_bar_obj.set_dark_mode(next_dark_mode)
    is_dark_mode: bool = fws_window_control_bar_obj.get_dark_mode()
    font_size: int = fws_window_control_bar_obj.get_font_size()
    lbl_status.configure(
        text=(
            f"テストウィンドウ状態: topmost={fws_window_control_bar_obj.get_topmost()}, "
            f"alpha={round(fws_window_control_bar_obj.get_alpha() * 100)}%, "
            f"dark_mode={is_dark_mode}, font_size={font_size}"
        )
    )
    log_callback(
        "fws_gui_wgt_window_control_bar",
        f"set_dark_mode({next_dark_mode}) 実行（dark_mode={is_dark_mode}, font_size={font_size}）",
    )


def _on_set_font_size_click(
    font_size: int,
    demo_state: dict[str, Any],
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        検証用制御バーの文字サイズを設定します。
    Description:
        起動中の制御バーに対して set_font_size を呼び出し、状態ラベルとログを更新します。
    Args:
        font_size: int - 設定する文字サイズ（pt）。
        demo_state: dict[str, Any] - テストウィンドウと制御バー参照を保持する辞書。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_window_control_bar_obj: fws_gui_wgt_window_control_bar.FwsWindowControlBar | None = (
        _get_active_control_bar(demo_state, lbl_status, log_callback)
    )
    if fws_window_control_bar_obj is None:
        return
    fws_window_control_bar_obj.set_font_size(font_size)
    is_dark_mode: bool = fws_window_control_bar_obj.get_dark_mode()
    applied_font_size: int = fws_window_control_bar_obj.get_font_size()
    lbl_status.configure(
        text=(
            f"テストウィンドウ状態: topmost={fws_window_control_bar_obj.get_topmost()}, "
            f"alpha={round(fws_window_control_bar_obj.get_alpha() * 100)}%, "
            f"dark_mode={is_dark_mode}, font_size={applied_font_size}"
        )
    )
    log_callback(
        "fws_gui_wgt_window_control_bar",
        f"set_font_size({font_size}) 実行（dark_mode={is_dark_mode}, font_size={applied_font_size}）",
    )


def _on_set_state_click(
    demo_state: dict[str, Any],
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        検証用制御バーへ set_state で一括状態を設定します。
    Description:
        dark_mode=True, topmost=True, alpha=0.8, font_size=11 を一括適用し、状態ラベルとログを更新します。
    Args:
        demo_state: dict[str, Any] - テストウィンドウと制御バー参照を保持する辞書。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_window_control_bar_obj: fws_gui_wgt_window_control_bar.FwsWindowControlBar | None = (
        _get_active_control_bar(demo_state, lbl_status, log_callback)
    )
    if fws_window_control_bar_obj is None:
        return
    fws_window_control_bar_obj.set_state(
        dark_mode=True,
        topmost=True,
        alpha=0.8,
        font_size=11,
    )
    state: dict[str, Any] = fws_window_control_bar_obj.get_state()
    lbl_status.configure(
        text=(
            f"テストウィンドウ状態: topmost={state['topmost']}, "
            f"alpha={round(state['alpha'] * 100)}%, dark_mode={state['dark_mode']}, "
            f"font_size={state['font_size']}"
        )
    )
    log_callback(
        "fws_gui_wgt_window_control_bar",
        f"set_state(dark_mode=True, topmost=True, alpha=0.8, font_size=11) 実行 -> {state}",
    )


def _on_get_state_click(
    demo_state: dict[str, Any],
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        検証用制御バーの現在状態を一括取得して表示します。
    Description:
        get_state() の戻り値辞書を状態ラベルとログへ出力します。
    Args:
        demo_state: dict[str, Any] - テストウィンドウと制御バー参照を保持する辞書。
        lbl_status: ttk.Label - 状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_window_control_bar_obj: fws_gui_wgt_window_control_bar.FwsWindowControlBar | None = (
        _get_active_control_bar(demo_state, lbl_status, log_callback)
    )
    if fws_window_control_bar_obj is None:
        return
    state: dict[str, Any] = fws_window_control_bar_obj.get_state()
    lbl_status.configure(
        text=(
            f"テストウィンドウ状態: topmost={state['topmost']}, "
            f"alpha={round(state['alpha'] * 100)}%, dark_mode={state['dark_mode']}, "
            f"font_size={state['font_size']}"
        )
    )
    log_callback(
        "fws_gui_wgt_window_control_bar",
        f"get_state() -> {state}",
    )
#endregion
