"""
Summary:
    fws_gui_util_window 単体動作確認デモモジュール。
Description:
    ボタン押下で開く専用の検証用 Toplevel ウィンドウに対してのみ、
    setup_child_window（-topmost / -alpha 継承確認含む） /
    inherit_parent_window_attributes / center_window_on_parent / restore_geometry /
    center_window / set_window_topmost / set_window_alpha / set_min_size /
    bring_to_front / bind_escape_to_close / get_normal_window_size / maximize_window /
    set_window_size を実行し、
    メインウィンドウを汚さずにウィンドウ操作を確認するデモUIを構築します。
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
#endregion


#region Public Functions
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
    Example:
        build_demo(frm_stage, log_callback)
        # -> None (デモUIを指定フレーム内へ構築)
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
    lbl_status.grid(row=6, column=0, pady=(8, 0), sticky=tk.W)

    window_state: dict[str, Any] = {"win_test": None}
    var_topmost: tk.BooleanVar = tk.BooleanVar(value=False)

    frm_row1: ttk.Frame = ttk.Frame(frm_root)
    frm_row1.grid(row=1, column=0, pady=(0, 6), sticky=tk.W)

    btn_open: ttk.Button = ttk.Button(
        frm_row1,
        text="テスト用 Toplevel を開く",
        command=partial(
            _on_open_test_window_click,
            frm_root,
            window_state,
            lbl_status,
            var_topmost,
            log_callback,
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

    frm_row3: ttk.Frame = ttk.Frame(frm_root)
    frm_row3.grid(row=3, column=0, pady=(6, 0), sticky=tk.W)

    btn_open_child: ttk.Button = ttk.Button(
        frm_row3,
        text="子Toplevelで継承確認 (setup_child_window)",
        command=partial(_on_open_child_inherit_click, window_state, log_callback),
    )
    btn_open_child.pack(side=tk.LEFT, padx=(0, 6))

    btn_get_normal_size: ttk.Button = ttk.Button(
        frm_row3,
        text="通常サイズ取得 (get_normal_window_size)",
        command=partial(_on_get_normal_size_click, window_state, log_callback),
    )
    btn_get_normal_size.pack(side=tk.LEFT, padx=(0, 6))

    btn_maximize: ttk.Button = ttk.Button(
        frm_row3,
        text="最大化 (maximize_window)",
        command=partial(_on_maximize_click, window_state, log_callback),
    )
    btn_maximize.pack(side=tk.LEFT, padx=(0, 6))

    btn_restore_normal: ttk.Button = ttk.Button(
        frm_row3,
        text="通常状態へ戻す (normal)",
        command=partial(_on_restore_normal_click, window_state, log_callback),
    )
    btn_restore_normal.pack(side=tk.LEFT)

    frm_row4: ttk.Frame = ttk.Frame(frm_root)
    frm_row4.grid(row=4, column=0, pady=(6, 0), sticky=tk.W)

    btn_center_clamp: ttk.Button = ttk.Button(
        frm_row4,
        text="負座標クランプ確認 (center_window)",
        command=partial(_on_center_clamp_click, window_state, log_callback),
    )
    btn_center_clamp.pack(side=tk.LEFT, padx=(0, 6))

    btn_restore_geom: ttk.Button = ttk.Button(
        frm_row4,
        text="サイズのみ復元 460x280 (restore_geometry)",
        command=partial(_on_restore_geometry_click, window_state, log_callback),
    )
    btn_restore_geom.pack(side=tk.LEFT, padx=(0, 6))

    btn_set_window_size: ttk.Button = ttk.Button(
        frm_row4,
        text="サイズ適用 460x280 (set_window_size)",
        command=partial(_on_set_window_size_click, window_state, log_callback),
    )
    btn_set_window_size.pack(side=tk.LEFT)

    frm_row5: ttk.Frame = ttk.Frame(frm_root)
    frm_row5.grid(row=5, column=0, pady=(6, 0), sticky=tk.W)

    btn_inherit_attrs: ttk.Button = ttk.Button(
        frm_row5,
        text="親属性継承 (inherit_parent_window_attributes)",
        command=partial(
            _on_inherit_attrs_click, frm_root, window_state, log_callback
        ),
    )
    btn_inherit_attrs.pack(side=tk.LEFT, padx=(0, 6))

    btn_center_on_parent: ttk.Button = ttk.Button(
        frm_row5,
        text="親中央配置 (center_window_on_parent)",
        command=partial(
            _on_center_on_parent_click, frm_root, window_state, log_callback
        ),
    )
    btn_center_on_parent.pack(side=tk.LEFT)
#endregion


#region Private Functions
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
    var_topmost: tk.BooleanVar,
    win_test: tk.Toplevel,
    event: tk.Event,
) -> None:
    """
    Summary:
        テスト用 Toplevel 破棄時に状態参照・ステータス表示・チェック状態をリセットします。
    Description:
        破棄イベント対象がテストウィンドウ自身である場合、参照をクリアし、
        親画面ウィジェットが生存していればラベルを未起動状態へ戻して最前面チェックを解除します。
    Args:
        window_state: dict[str, Any] - テストウィンドウ参照を保持する状態辞書。
        lbl_status: ttk.Label - ウィンドウ状態表示ラベル。
        var_topmost: tk.BooleanVar - 最前面固定状態変数。
        win_test: tk.Toplevel - 監視対象のテスト用ウィンドウ。
        event: tk.Event - Tkinter Destroy イベントオブジェクト。
    Returns:
        None - 戻り値なし。
    """
    if event.widget is win_test:
        window_state["win_test"] = None
        if lbl_status.winfo_exists():
            lbl_status.configure(text="テストウィンドウ状態: 未起動")
            # 次回起動時の初期状態（topmost=False）とチェック表示の不整合を防ぐ
            var_topmost.set(False)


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
    var_topmost: tk.BooleanVar,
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
        var_topmost: tk.BooleanVar - 最前面固定状態変数。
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
        win_test, parent_frame, "380x220", default_width=380, default_height=220
    )
    fws_gui_util_window.bind_escape_to_close(win_test)
    window_state["win_test"] = win_test
    lbl_status.configure(text="テストウィンドウ状態: 起動中 (Escキーでも閉じられます)")
    win_test.bind(
        "<Destroy>",
        partial(
            _on_test_window_destroy, window_state, lbl_status, var_topmost, win_test
        ),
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
        "setup_child_window(win_test, parent_frame[ttk.Frame]) + bind_escape_to_close によりテスト用 Toplevel を起動しました",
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


def _on_center_clamp_click(
    window_state: dict[str, Any],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        画面解像度超過サイズで center_window() を実行し、負座標クランプを確認します。
    Description:
        起動中のテストウィンドウに対し画面幅+200・画面高+200で center_window() を適用し、
        update_idletasks() 後のジオメトリ（+0+0）をログ出力した上で直後に 420x260 へ戻します。
    Args:
        window_state: dict[str, Any] - テストウィンドウ参照を保持する状態辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    win_test: tk.Toplevel | None = _get_active_test_window(window_state, log_callback)
    if win_test is None:
        return
    screen_w: int = win_test.winfo_screenwidth()
    screen_h: int = win_test.winfo_screenheight()
    fws_gui_util_window.center_window(win_test, screen_w + 200, screen_h + 200)
    win_test.update_idletasks()
    clamped_geometry: str = win_test.geometry()
    # 操作性維持のためクランプ結果取得後に通常検証サイズの中央配置へ戻す
    fws_gui_util_window.center_window(win_test, 420, 260)
    log_callback(
        "fws_gui_util_window",
        f"負座標クランプ確認 ({screen_w + 200}x{screen_h + 200}) -> geometry={clamped_geometry}（直後に 420x260 へ復元）",
    )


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
        parent_frame,
        "380x220",
        default_width=380,
        default_height=220,
    )
    log_callback(
        "fws_gui_util_window",
        "setup_child_window(win_test, parent_frame[ttk.Frame], ...) 実行",
    )


def _on_open_child_inherit_click(
    window_state: dict[str, Any],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        検証用 Toplevel を親として子 Toplevel を開き、-topmost / -alpha の継承を確認します。
    Description:
        起動中の検証用 Toplevel（win_test）から setup_child_window を呼び出して子 Toplevel を生成し、
        親ウィンドウの最前面属性・透過度属性が子ウィンドウへ自動継承されることを確認します。
    Args:
        window_state: dict[str, Any] - テストウィンドウ参照を保持する状態辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    win_test: tk.Toplevel | None = _get_active_test_window(window_state, log_callback)
    if win_test is None:
        return

    win_child: tk.Toplevel = tk.Toplevel(win_test)
    win_child.title("継承確認用 子 Toplevel")
    fws_gui_util_window.setup_child_window(
        win_child, win_test, "320x160", default_width=320, default_height=160
    )
    fws_gui_util_window.bind_escape_to_close(win_child)

    inherited_topmost: bool = bool(win_child.attributes("-topmost"))
    inherited_alpha: float = float(win_child.attributes("-alpha"))

    frm_child: ttk.Frame = ttk.Frame(win_child, padding=14)
    frm_child.pack(fill=tk.BOTH, expand=True)

    lbl_child_msg: ttk.Label = ttk.Label(
        frm_child,
        text=(
            "setup_child_window で生成された子ウィンドウです。\n"
            f"継承 -topmost: {inherited_topmost}\n"
            f"継承 -alpha: {inherited_alpha:.2f}\n"
            "（Esc キーまたは下のボタンで閉じられます）"
        ),
        justify=tk.LEFT,
    )
    lbl_child_msg.pack(anchor=tk.W, pady=(0, 12))

    btn_child_close: ttk.Button = ttk.Button(
        frm_child,
        text="閉じる",
        command=partial(_on_close_test_window_click, win_child),
    )
    btn_child_close.pack(anchor=tk.E)

    log_callback(
        "fws_gui_util_window",
        f"子Toplevel起動: topmost={inherited_topmost}, alpha={inherited_alpha:.2f}",
    )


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


def _on_get_normal_size_click(
    window_state: dict[str, Any],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        get_normal_window_size() の結果と現在のウィンドウ状態をログ出力します。
    Description:
        起動中のテスト用 Toplevel に対して get_normal_window_size() を呼び出し、
        戻り値と state() を確認ログとして出力します。
    Args:
        window_state: dict[str, Any] - テストウィンドウ参照を保持する状態辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    win_test: tk.Toplevel | None = _get_active_test_window(window_state, log_callback)
    if win_test is None:
        return
    normal_size: tuple[int, int] | None = fws_gui_util_window.get_normal_window_size(
        win_test
    )
    window_state_str: str = win_test.state()
    log_callback(
        "fws_gui_util_window",
        f"get_normal_window_size(win_test) -> {normal_size} (state={window_state_str})",
    )


def _on_maximize_click(
    window_state: dict[str, Any],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        maximize_window() でテスト用 Toplevel を最大化します。
    Description:
        最大化状態にして get_normal_window_size() が None を返すことを確認できるようにします。
    Args:
        window_state: dict[str, Any] - テストウィンドウ参照を保持する状態辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    win_test: tk.Toplevel | None = _get_active_test_window(window_state, log_callback)
    if win_test is None:
        return
    fws_gui_util_window.maximize_window(win_test)
    log_callback("fws_gui_util_window", "maximize_window(win_test) 実行")


def _on_restore_normal_click(
    window_state: dict[str, Any],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        テスト用 Toplevel の表示状態を通常状態（normal）へ戻します。
    Description:
        win_test.state("normal") を実行し、ログへ通知します。
    Args:
        window_state: dict[str, Any] - テストウィンドウ参照を保持する状態辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    win_test: tk.Toplevel | None = _get_active_test_window(window_state, log_callback)
    if win_test is None:
        return
    win_test.state("normal")
    log_callback("fws_gui_util_window", 'win_test.state("normal") 実行')


def _on_restore_geometry_click(
    window_state: dict[str, Any],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        restore_geometry() でテスト用 Toplevel のサイズ（WxH）のみを復元します。
    Description:
        座標情報付きのジオメトリ文字列を渡し、位置を保持したままサイズのみ 460x280 に更新します。
    Args:
        window_state: dict[str, Any] - テストウィンドウ参照を保持する状態辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    win_test: tk.Toplevel | None = _get_active_test_window(window_state, log_callback)
    if win_test is None:
        return
    fws_gui_util_window.restore_geometry(win_test, "460x280+999+999")
    log_callback(
        "fws_gui_util_window",
        'restore_geometry(win_test, "460x280+999+999") 実行（サイズのみ適用）',
    )


def _on_inherit_attrs_click(
    parent_frame: ttk.Frame,
    window_state: dict[str, Any],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        inherit_parent_window_attributes() で親トップレベルの属性をテスト用 Toplevel へ継承します。
    Description:
        親ウィンドウの最前面・透過度属性を継承し、適用後の属性値をログへ出力します。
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
    top_parent: tk.Misc = fws_gui_util_window.inherit_parent_window_attributes(
        win_test, parent_frame
    )
    log_callback(
        "fws_gui_util_window",
        f"inherit_parent_window_attributes() 完了: parent={top_parent.winfo_class()}, "
        f"topmost={bool(win_test.attributes('-topmost'))}, "
        f"alpha={float(win_test.attributes('-alpha')):.2f}",
    )


def _on_center_on_parent_click(
    parent_frame: ttk.Frame,
    window_state: dict[str, Any],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        center_window_on_parent() でテスト用 Toplevel を実測サイズのまま親中央へ再配置します。
    Description:
        width / height 省略呼び出しにより現在の実測サイズを保持したまま親ウィンドウ中央へ移動します。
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
    fws_gui_util_window.center_window_on_parent(win_test, parent_frame)
    log_callback(
        "fws_gui_util_window",
        "center_window_on_parent(win_test, parent_frame) 実行（実測サイズで中央配置）",
    )


def _on_set_window_size_click(
    window_state: dict[str, Any],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        set_window_size() でテスト用 Toplevel のサイズ（WxH）のみを適用します。
    Description:
        幅・高さを検証して 460x280 に更新し、イベントログへ出力します。
    Args:
        window_state: dict[str, Any] - テストウィンドウ参照を保持する状態辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    win_test: tk.Toplevel | None = _get_active_test_window(window_state, log_callback)
    if win_test is None:
        return
    fws_gui_util_window.set_window_size(win_test, 460, 280)
    log_callback(
        "fws_gui_util_window",
        "set_window_size(win_test, 460, 280) 実行",
    )
#endregion
