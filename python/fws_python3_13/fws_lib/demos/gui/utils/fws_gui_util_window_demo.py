"""
Summary:
    fws_gui_util_window 単体動作確認デモモジュール。
Description:
    ボタン押下で開く専用の検証用 Toplevel ウィンドウに対してのみ、
    setup_child_window / center_window / set_window_topmost / set_window_alpha /
    set_min_size / bring_to_front / bind_escape_to_close を実行し、
    メインウィンドウを汚さずにウィンドウ操作を確認するデモUIを構築します。
Attachment:
    なし
Version:
    2.3.0.0
"""

from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_window


def _get_active_test_window(
    window_state: dict[str, Any],
    log_callback: Callable[[str, str], None],
) -> tk.Toplevel | None:
    """
    Summary:
        有効なテスト用 Toplevel インスタンスを取得します。
    Description:
        状態辞書からテストウィンドウ参照を取得し、未起動または破棄済みの場合はログ通知して None を返却します。
    Args:
        window_state: dict[str, Any] - テストウィンドウ参照を保持する状態辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        tk.Toplevel | None - 有効なテストウィンドウ。未起動時は None。
    """
    win_test: tk.Toplevel | None = window_state.get("win_test")
    if win_test is None or not win_test.winfo_exists():
        log_callback(
            "fws_gui_util_window",
            "先に「テスト用 Toplevel を開く」ボタンを押して対象ウィンドウを起動してください",
        )
        return None
    return win_test


def _on_test_window_destroy(
    window_state: dict[str, Any],
    lbl_status: ttk.Label,
    win_test: tk.Toplevel,
    event: tk.Event,
) -> None:
    """
    Summary:
        テスト用 Toplevel 破棄時に状態参照とステータス表示を更新します。
    Description:
        破棄イベント対象がテストウィンドウ自身である場合、参照をクリアしラベルを未起動状態へ更新します。
    Args:
        window_state: dict[str, Any] - テストウィンドウ参照を保持する状態辞書。
        lbl_status: ttk.Label - ウィンドウ状態表示ラベル。
        win_test: tk.Toplevel - 監視対象のテスト用ウィンドウ。
        event: tk.Event - Tkinter Destroy イベントオブジェクト。
    Returns:
        None - 戻り値なし。
    """
    if event.widget is win_test:
        window_state["win_test"] = None
        if lbl_status.winfo_exists():
            lbl_status.configure(text="テストウィンドウ状態: 未起動")


def _on_close_test_window_click(win_test: tk.Toplevel) -> None:
    """
    Summary:
        テスト用 Toplevel 内の閉じるボタン押下時にウィンドウを破棄します。
    Description:
        テスト用子ウィンドウの destroy() を呼び出して閉じます。
    Args:
        win_test: tk.Toplevel - 閉じる対象のテスト用ウィンドウ。
    Returns:
        None - 戻り値なし。
    """
    win_test.destroy()


def _on_open_test_window_click(
    parent_frame: ttk.Frame,
    window_state: dict[str, Any],
    lbl_status: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        操作対象の隔離されたテスト用 Toplevel を生成して親中央へ配置します。
    Description:
        既存テストウィンドウがある場合は前面表示し、未起動時は新規作成して
        setup_child_window および bind_escape_to_close を適用します。
    Args:
        parent_frame: ttk.Frame - デモルートフレーム。
        window_state: dict[str, Any] - テストウィンドウ参照を保持する状態辞書。
        lbl_status: ttk.Label - ウィンドウ状態表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    existing: tk.Toplevel | None = window_state.get("win_test")
    if existing is not None and existing.winfo_exists():
        fws_gui_util_window.bring_to_front(existing)
        log_callback("fws_gui_util_window", "既存のテストウィンドウを前面表示しました")
        return

    parent_top: tk.Misc = parent_frame.winfo_toplevel()
    win_test: tk.Toplevel = tk.Toplevel(parent_top)
    win_test.title("fws_gui_util_window 検証用 Toplevel")
    fws_gui_util_window.setup_child_window(
        win_test, parent_top, "380x220", default_width=380, default_height=220
    )
    fws_gui_util_window.bind_escape_to_close(win_test)
    window_state["win_test"] = win_test
    lbl_status.configure(text="テストウィンドウ状態: 起動中 (Escキーでも閉じられます)")
    win_test.bind(
        "<Destroy>",
        partial(_on_test_window_destroy, window_state, lbl_status, win_test),
        add="+",
    )

    frm_box: ttk.Frame = ttk.Frame(win_test, padding=14)
    frm_box.pack(fill=tk.BOTH, expand=True)

    lbl_msg: ttk.Label = ttk.Label(
        frm_box,
        text=(
            "fws_gui_util_window 検証対象ウィンドウです。\n"
            "デモ画面のボタン操作はこのウィンドウにのみ適用されます。\n"
            "（Esc キーまたは下のボタンで閉じられます）"
        ),
        justify=tk.LEFT,
    )
    lbl_msg.pack(anchor=tk.W, pady=(0, 12))

    btn_close: ttk.Button = ttk.Button(
        frm_box,
        text="閉じる",
        command=partial(_on_close_test_window_click, win_test),
    )
    btn_close.pack(anchor=tk.E)

    log_callback(
        "fws_gui_util_window",
        "setup_child_window + bind_escape_to_close によりテスト用 Toplevel を起動しました",
    )


def _on_center_screen_click(
    window_state: dict[str, Any],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        center_window() でテスト用 Toplevel をディスプレイ中央へ配置します。
    Description:
        起動中のテストウィンドウに対してサイズ 420x260 で画面中央配置を実行します。
    Args:
        window_state: dict[str, Any] - テストウィンドウ参照を保持する状態辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    win_test: tk.Toplevel | None = _get_active_test_window(window_state, log_callback)
    if win_test is None:
        return
    fws_gui_util_window.center_window(win_test, 420, 260)
    log_callback("fws_gui_util_window", "center_window(win_test, 420, 260) 実行")


def _on_setup_child_click(
    parent_frame: ttk.Frame,
    window_state: dict[str, Any],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        setup_child_window() でテスト用 Toplevel を親画面中央へ再配置します。
    Description:
        親ウィンドウの最前面属性継承および親中央へのジオメトリ配置を再実行します。
    Args:
        parent_frame: ttk.Frame - デモルートフレーム。
        window_state: dict[str, Any] - テストウィンドウ参照を保持する状態辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    win_test: tk.Toplevel | None = _get_active_test_window(window_state, log_callback)
    if win_test is None:
        return
    fws_gui_util_window.setup_child_window(
        win_test,
        parent_frame.winfo_toplevel(),
        "380x220",
        default_width=380,
        default_height=220,
    )
    log_callback("fws_gui_util_window", "setup_child_window(win_test, ...) 実行")


def _on_toggle_topmost_click(
    var_topmost: tk.BooleanVar,
    window_state: dict[str, Any],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        set_window_topmost() でテスト用 Toplevel の最前面固定を切り替えます。
    Description:
        チェックボタン状態に応じてテストウィンドウの topmost 属性を更新します。
    Args:
        var_topmost: tk.BooleanVar - 最前面固定状態変数。
        window_state: dict[str, Any] - テストウィンドウ参照を保持する状態辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    win_test: tk.Toplevel | None = _get_active_test_window(window_state, log_callback)
    if win_test is None:
        var_topmost.set(False)
        return
    is_topmost: bool = bool(var_topmost.get())
    fws_gui_util_window.set_window_topmost(win_test, is_topmost)
    log_callback("fws_gui_util_window", f"set_window_topmost(win_test, {is_topmost}) 実行")


def _on_set_alpha_click(
    alpha: float,
    window_state: dict[str, Any],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        set_window_alpha() でテスト用 Toplevel の透過度を変更します。
    Description:
        指定された透過度（0.0〜1.0）をテストウィンドウへ適用します。
    Args:
        alpha: float - 設定する透過度。
        window_state: dict[str, Any] - テストウィンドウ参照を保持する状態辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    win_test: tk.Toplevel | None = _get_active_test_window(window_state, log_callback)
    if win_test is None:
        return
    fws_gui_util_window.set_window_alpha(win_test, alpha)
    log_callback("fws_gui_util_window", f"set_window_alpha(win_test, {alpha}) 実行")


def _on_set_min_size_click(
    window_state: dict[str, Any],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        set_min_size() でテスト用 Toplevel の最小サイズを設定します。
    Description:
        テストウィンドウの最小幅・最小高さを 320x180 に制限します。
    Args:
        window_state: dict[str, Any] - テストウィンドウ参照を保持する状態辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    win_test: tk.Toplevel | None = _get_active_test_window(window_state, log_callback)
    if win_test is None:
        return
    fws_gui_util_window.set_min_size(win_test, 320, 180)
    log_callback("fws_gui_util_window", "set_min_size(win_test, 320, 180) 実行")


def _on_bring_front_click(
    window_state: dict[str, Any],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        bring_to_front() でテスト用 Toplevel を前面アクティブ化します。
    Description:
        テストウィンドウを最前面へ持ち上げて強制フォーカスを当てます。
    Args:
        window_state: dict[str, Any] - テストウィンドウ参照を保持する状態辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    win_test: tk.Toplevel | None = _get_active_test_window(window_state, log_callback)
    if win_test is None:
        return
    fws_gui_util_window.bring_to_front(win_test)
    log_callback("fws_gui_util_window", "bring_to_front(win_test) 実行")


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_gui_util_window の単体動作確認ステージを構築します。
    Description:
        本体メインウィンドウを変更せずに、ボタンで開く専用 Toplevel 上で
        各ウィンドウユーティリティ関数を確認できるデモUIを構築します。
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

    lbl_guide: ttk.Label = ttk.Label(
        frm_root,
        text=(
            "本体メインウィンドウを保護するため、操作対象はボタンで開く専用 Toplevel に隔離しています。"
        ),
    )
    lbl_guide.grid(row=0, column=0, pady=(0, 8), sticky=tk.W)

    lbl_status: ttk.Label = ttk.Label(frm_root, text="テストウィンドウ状態: 未起動")
    lbl_status.grid(row=3, column=0, pady=(8, 0), sticky=tk.W)

    window_state: dict[str, Any] = {"win_test": None}

    frm_row1: ttk.Frame = ttk.Frame(frm_root)
    frm_row1.grid(row=1, column=0, pady=(0, 6), sticky=tk.W)

    btn_open: ttk.Button = ttk.Button(
        frm_row1,
        text="テスト用 Toplevel を開く",
        command=partial(
            _on_open_test_window_click, frm_root, window_state, lbl_status, log_callback
        ),
    )
    btn_open.pack(side=tk.LEFT, padx=(0, 6))

    btn_setup_child: ttk.Button = ttk.Button(
        frm_row1,
        text="親中央配置 (setup_child_window)",
        command=partial(
            _on_setup_child_click, frm_root, window_state, log_callback
        ),
    )
    btn_setup_child.pack(side=tk.LEFT, padx=(0, 6))

    btn_center: ttk.Button = ttk.Button(
        frm_row1,
        text="画面中央配置 (center_window)",
        command=partial(_on_center_screen_click, window_state, log_callback),
    )
    btn_center.pack(side=tk.LEFT, padx=(0, 6))

    btn_front: ttk.Button = ttk.Button(
        frm_row1,
        text="前面表示 (bring_to_front)",
        command=partial(_on_bring_front_click, window_state, log_callback),
    )
    btn_front.pack(side=tk.LEFT)

    frm_row2: ttk.Frame = ttk.Frame(frm_root)
    frm_row2.grid(row=2, column=0, sticky=tk.W)

    var_topmost: tk.BooleanVar = tk.BooleanVar(value=False)
    chk_topmost: ttk.Checkbutton = ttk.Checkbutton(
        frm_row2,
        text="最前面固定 (set_window_topmost)",
        variable=var_topmost,
        command=partial(
            _on_toggle_topmost_click, var_topmost, window_state, log_callback
        ),
    )
    chk_topmost.pack(side=tk.LEFT, padx=(0, 8))

    btn_alpha_75: ttk.Button = ttk.Button(
        frm_row2,
        text="半透明 0.75 (set_window_alpha)",
        command=partial(_on_set_alpha_click, 0.75, window_state, log_callback),
    )
    btn_alpha_75.pack(side=tk.LEFT, padx=(0, 6))

    btn_alpha_100: ttk.Button = ttk.Button(
        frm_row2,
        text="不透明 1.0 (set_window_alpha)",
        command=partial(_on_set_alpha_click, 1.0, window_state, log_callback),
    )
    btn_alpha_100.pack(side=tk.LEFT, padx=(0, 6))

    btn_min_size: ttk.Button = ttk.Button(
        frm_row2,
        text="最小サイズ設定 (set_min_size)",
        command=partial(_on_set_min_size_click, window_state, log_callback),
    )
    btn_min_size.pack(side=tk.LEFT)
