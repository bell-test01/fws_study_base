"""
Summary:
    fws_gui_util_tkinter 単体動作確認デモモジュール。
Description:
    create_scrollable_treeview による縦横スクロール付き Treeview 構築、
    ボタンで開く専用 Toplevel を対象とした save_geometry / restore_geometry 動作、
    FwsDebouncer による連続キー入力の遅延集約・キャンセル動作、
    および copy_to_clipboard / get_clipboard_text の動作を確認するデモUIを構築します。
Attachment:
    なし
Version:
    5.5.0.0
"""

from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk
from typing import Any

from fws_lib.gui.utils import fws_gui_util_tkinter


def _on_test_window_destroy(
    window_state: dict[str, Any],
    win_test: tk.Toplevel,
    event: tk.Event,
) -> None:
    """
    Summary:
        テスト用 Toplevel 破棄時に参照をクリアします。
    Description:
        破棄イベント対象がテスト用 Toplevel 自身である場合に管理辞書の参照を None へ戻します。
    Args:
        window_state: dict[str, Any] - テストウィンドウ参照を保持する状態辞書。
        win_test: tk.Toplevel - 監視対象のテスト用 Toplevel ウィンドウ。
        event: tk.Event - Tkinter Destroy イベントオブジェクト。
    Returns:
        None - 戻り値なし。
    """
    if event.widget is win_test:
        window_state["win_test"] = None


def _on_save_test_geom_click(
    win_test: tk.Toplevel,
    ent_geom: ttk.Entry,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        テスト用 Toplevel の現在サイズ（WxH）を save_geometry で取得します。
    Description:
        テスト用ウィンドウからサイズ文字列のみを抽出し、入力欄とイベントログへ反映します。
    Args:
        win_test: tk.Toplevel - 計測対象のテスト用ウィンドウ。
        ent_geom: ttk.Entry - ジオメトリ文字列入力・表示欄。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    geom_str: str = fws_gui_util_tkinter.save_geometry(win_test)  # type: ignore[arg-type]
    ent_geom.delete(0, tk.END)
    ent_geom.insert(0, geom_str)
    log_callback("fws_gui_util_tkinter", f"save_geometry() -> '{geom_str}'")


def _on_restore_test_geom_click(
    win_test: tk.Toplevel,
    ent_geom: ttk.Entry,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        入力されたサイズ文字列（WxH）を restore_geometry でテストウィンドウへ復元します。
    Description:
        入力欄のサイズ文字列を読み取り、テスト用ウィンドウのサイズのみを更新します。
    Args:
        win_test: tk.Toplevel - サイズ適用対象のテスト用ウィンドウ。
        ent_geom: ttk.Entry - ジオメトリ文字列入力欄。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    geom_str: str = ent_geom.get().strip() or "420x260"
    fws_gui_util_tkinter.restore_geometry(win_test, geom_str)  # type: ignore[arg-type]
    log_callback("fws_gui_util_tkinter", f"restore_geometry('{geom_str}') 実行")


def _on_open_geometry_window_click(
    parent_frame: ttk.Frame,
    window_state: dict[str, Any],
    ent_geom: ttk.Entry,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        save_geometry / restore_geometry 検証用の隔離された Toplevel を開きます。
    Description:
        既にテストウィンドウが存在する場合は前面表示し、未起動時は新規 Toplevel と操作ボタンを生成します。
    Args:
        parent_frame: ttk.Frame - デモルートフレーム。
        window_state: dict[str, Any] - テストウィンドウ参照を保持する状態辞書。
        ent_geom: ttk.Entry - ジオメトリ文字列入力・表示欄。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    existing: tk.Toplevel | None = window_state.get("win_test")
    if existing is not None and existing.winfo_exists():
        existing.lift()
        existing.focus_force()
        return

    win_test: tk.Toplevel = tk.Toplevel(parent_frame.winfo_toplevel())
    win_test.title("save_geometry / restore_geometry 確認用 Toplevel")
    win_test.geometry("380x220")
    window_state["win_test"] = win_test
    win_test.bind(
        "<Destroy>",
        partial(_on_test_window_destroy, window_state, win_test),
        add="+",
    )

    frm_box: ttk.Frame = ttk.Frame(win_test, padding=12)
    frm_box.pack(fill=tk.BOTH, expand=True)

    lbl_info: ttk.Label = ttk.Label(
        frm_box,
        text="このウィンドウのサイズを手動変更してから「サイズ取得」または「サイズ復元」を試せます。",
        wraplength=340,
        justify=tk.LEFT,
    )
    lbl_info.pack(anchor=tk.W, pady=(0, 10))

    frm_btns: ttk.Frame = ttk.Frame(frm_box)
    frm_btns.pack(anchor=tk.W)

    btn_save: ttk.Button = ttk.Button(
        frm_btns,
        text="現在サイズ取得 (save_geometry)",
        command=partial(_on_save_test_geom_click, win_test, ent_geom, log_callback),
    )
    btn_save.pack(side=tk.LEFT, padx=(0, 6))

    btn_restore: ttk.Button = ttk.Button(
        frm_btns,
        text="入力サイズ復元 (restore_geometry)",
        command=partial(_on_restore_test_geom_click, win_test, ent_geom, log_callback),
    )
    btn_restore.pack(side=tk.LEFT)

    log_callback("fws_gui_util_tkinter", "検証用 Toplevel を開きました")


def _format_debounce_status(debounce_state: dict[str, Any], status_text: str) -> str:
    """
    Summary:
        FwsDebouncer デモ表示用の状態文字列を整形します。
    Description:
        入力回数、コールバック発火回数、および現在の状態メッセージを連結して返却します。
    Args:
        debounce_state: dict[str, Any] - 入力回数・発火回数等を保持する状態辞書。
        status_text: str - 表示する補助状態テキスト。
    Returns:
        str - ラベル表示用の整形済み状態文字列。
    """
    return (
        f"入力回数: {debounce_state['input_count']} | "
        f"発火回数: {debounce_state['fire_count']} | "
        f"{status_text}"
    )


def _on_debounce_executed(
    ent_debounce: ttk.Entry,
    debounce_state: dict[str, Any],
    lbl_debounce_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsDebouncer により遅延集約された確定処理を実行します。
    Description:
        発火回数をインクリメントし、現在の Entry 文字列を確定結果としてラベル表示およびログ出力します。
    Args:
        ent_debounce: ttk.Entry - 連続入力対象の Entry ウィジェット。
        debounce_state: dict[str, Any] - 入力回数・発火回数等を保持する状態辞書。
        lbl_debounce_result: ttk.Label - デバウンス結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    debounce_state["fire_count"] += 1
    confirmed_text: str = ent_debounce.get()
    status_text: str = f"確定結果: '{confirmed_text}'"
    lbl_debounce_result.configure(text=_format_debounce_status(debounce_state, status_text))
    log_callback(
        "FwsDebouncer",
        f"確定実行 (#{debounce_state['fire_count']}, 入力累積={debounce_state['input_count']}): '{confirmed_text}'",
    )


def _on_debounce_key_release(
    debounce_state: dict[str, Any],
    lbl_debounce_result: ttk.Label,
    _event: tk.Event | None = None,
) -> None:
    """
    Summary:
        デバウンス入力欄のキー離上時に入力回数と待機中表示を更新します。
    Description:
        KeyRelease ごとに入力回数を加算し、遅延実行待ち状態であることをラベルへ反映します。
    Args:
        debounce_state: dict[str, Any] - 入力回数・発火回数等を保持する状態辞書。
        lbl_debounce_result: ttk.Label - デバウンス結果表示ラベル。
        _event: tk.Event | None - Tkinter KeyRelease イベントオブジェクト（省略可）。
    Returns:
        None - 戻り値なし。
    """
    debounce_state["input_count"] += 1
    lbl_debounce_result.configure(
        text=_format_debounce_status(debounce_state, "状態: 500ms 遅延待機中...")
    )


def _on_cancel_debounce_click(
    fws_debouncer_obj: fws_gui_util_tkinter.FwsDebouncer,
    debounce_state: dict[str, Any],
    lbl_debounce_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        保留中の FwsDebouncer 遅延実行予約をキャンセルします。
    Description:
        cancel() を呼び出して未実行タイマーを取り消し、結果ラベルとイベントログを更新します。
    Args:
        fws_debouncer_obj: fws_gui_util_tkinter.FwsDebouncer - 対象デバウンサーインスタンス。
        debounce_state: dict[str, Any] - 入力回数・発火回数等を保持する状態辞書。
        lbl_debounce_result: ttk.Label - デバウンス結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_debouncer_obj.cancel()
    lbl_debounce_result.configure(
        text=_format_debounce_status(debounce_state, "状態: 予約キャンセル済み")
    )
    log_callback("FwsDebouncer", "cancel() により保留中の遅延実行をキャンセルしました")


def _on_tree_select(
    trv_sample: ttk.Treeview,
    log_callback: Callable[[str, str], None],
    _event: tk.Event | None = None,
) -> None:
    """
    Summary:
        スクロール付き Treeview の選択行をログへ記録します。
    Description:
        Treeview の現在選択アイテムから列値タプルを取得し、イベントログへ追記します。
    Args:
        trv_sample: ttk.Treeview - 対象の Treeview ウィジェット。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        _event: tk.Event | None - Tkinter 選択イベントオブジェクト（省略可）。
    Returns:
        None - 戻り値なし。
    """
    selected: tuple[str, ...] = trv_sample.selection()
    if not selected:
        return
    values: Any = trv_sample.item(selected[0], "values")
    log_callback("create_scrollable_treeview", f"選択行: {values}")


def _on_copy_clipboard_click(
    parent_frame: ttk.Frame,
    ent_clipboard: ttk.Entry,
    lbl_clipboard_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        入力欄のテキストを copy_to_clipboard でクリップボードへコピーします。
    Description:
        子ウィジェット（ttk.Frame）を渡してクリップボードへ文字列を格納し、結果ラベルとログを更新します。
    Args:
        parent_frame: ttk.Frame - copy_to_clipboard へ渡す親フレーム（子ウィジェット）。
        ent_clipboard: ttk.Entry - コピー対象テキスト入力欄。
        lbl_clipboard_result: ttk.Label - クリップボード操作結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    text: str = ent_clipboard.get()
    fws_gui_util_tkinter.copy_to_clipboard(parent_frame, text)
    lbl_clipboard_result.configure(text=f"結果: コピー完了 -> '{text}'")
    log_callback("fws_gui_util_tkinter", f"copy_to_clipboard(frm_root, '{text}') 完了")


def _on_get_clipboard_click(
    parent_frame: ttk.Frame,
    lbl_clipboard_result: ttk.Label,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        get_clipboard_text でクリップボードの文字列を取得します。
    Description:
        子ウィジェット（ttk.Frame）を渡してクリップボード文字列を取得し、結果ラベルとログへ表示します。
    Args:
        parent_frame: ttk.Frame - get_clipboard_text へ渡す親フレーム（子ウィジェット）。
        lbl_clipboard_result: ttk.Label - クリップボード操作結果表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    text: str = fws_gui_util_tkinter.get_clipboard_text(parent_frame, default="(空)")
    lbl_clipboard_result.configure(text=f"結果: 取得値 -> '{text}'")
    log_callback("fws_gui_util_tkinter", f"get_clipboard_text(frm_root) -> '{text}'")


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        fws_gui_util_tkinter の単体動作確認ステージを構築します。
    Description:
        create_scrollable_treeview による縦横スクロール付き Treeview、
        隔離 Toplevel 上で save_geometry / restore_geometry を試すツールバー、
        FwsDebouncer の遅延集約・キャンセルを確認するセクション、
        および copy_to_clipboard / get_clipboard_text を確認するセクションを構築します。
    Args:
        parent: ttk.Frame - デモウィジェット配置先の親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    Example:
        build_demo(parent_frame, log_callback)
        # -> None（各種 Tkinter ユーティリティ動作確認用のデモUIを構築）
    """
    parent.columnconfigure(0, weight=1)
    parent.rowconfigure(0, weight=1)

    frm_root: ttk.Frame = ttk.Frame(parent)
    frm_root.grid(row=0, column=0, sticky=tk.NSEW)
    frm_root.columnconfigure(0, weight=1)
    frm_root.rowconfigure(1, weight=1)

    frm_toolbar: ttk.Frame = ttk.Frame(frm_root)
    frm_toolbar.grid(row=0, column=0, pady=(0, 8), sticky=tk.EW)

    lbl_geom: ttk.Label = ttk.Label(frm_toolbar, text="保存サイズ(WxH):")
    lbl_geom.pack(side=tk.LEFT, padx=(0, 6))

    ent_geom: ttk.Entry = ttk.Entry(frm_toolbar, width=14)
    ent_geom.insert(0, "460x280")
    ent_geom.pack(side=tk.LEFT, padx=(0, 8))

    window_state: dict[str, Any] = {"win_test": None}
    btn_open_win: ttk.Button = ttk.Button(
        frm_toolbar,
        text="ジオメトリ検証用 Toplevel を開く",
        command=partial(
            _on_open_geometry_window_click,
            frm_root,
            window_state,
            ent_geom,
            log_callback,
        ),
    )
    btn_open_win.pack(side=tk.LEFT)

    frm_tree: ttk.Frame = ttk.Frame(frm_root)
    frm_tree.grid(row=1, column=0, sticky=tk.NSEW)
    frm_tree.columnconfigure(0, weight=1)
    frm_tree.rowconfigure(0, weight=1)

    trv_sample, scb_v, scb_h = fws_gui_util_tkinter.create_scrollable_treeview(frm_tree)
    trv_sample.configure(
        columns=("id", "module", "description"), show="headings", height=8
    )
    trv_sample.heading("id", text="ID")
    trv_sample.heading("module", text="モジュール名")
    trv_sample.heading("description", text="横スクロール確認用説明列")
    trv_sample.column("id", width=60, stretch=False, anchor=tk.CENTER)
    trv_sample.column("module", width=220, stretch=False)
    trv_sample.column("description", width=520, stretch=False)

    trv_sample.grid(row=0, column=0, sticky=tk.NSEW)
    scb_v.grid(row=0, column=1, sticky=tk.NS)
    scb_h.grid(row=1, column=0, sticky=tk.EW)

    idx: int
    for idx in range(1, 21):
        trv_sample.insert(
            "",
            tk.END,
            values=(
                f"{idx:02d}",
                f"fws_sample_module_{idx:02d}.py",
                f"create_scrollable_treeview 行 {idx:02d} - 縦横スクロールバー動作確認用テキストデータ",
            ),
        )

    trv_sample.bind(
        "<<TreeviewSelect>>",
        partial(_on_tree_select, trv_sample, log_callback),
    )

    frm_debounce: ttk.LabelFrame = ttk.LabelFrame(
        frm_root,
        text="FwsDebouncer 動作確認 (delay_ms=500)",
        padding=8,
    )
    frm_debounce.grid(row=2, column=0, pady=(8, 0), sticky=tk.EW)
    frm_debounce.columnconfigure(1, weight=1)

    lbl_debounce_guide: ttk.Label = ttk.Label(
        frm_debounce,
        text="連続入力すると最後のキー入力から 500ms 後に1回だけ確定実行されます。",
    )
    lbl_debounce_guide.grid(row=0, column=0, columnspan=3, pady=(0, 6), sticky=tk.W)

    lbl_debounce_input: ttk.Label = ttk.Label(frm_debounce, text="連続入力:")
    lbl_debounce_input.grid(row=1, column=0, padx=(0, 6), sticky=tk.W)

    ent_debounce: ttk.Entry = ttk.Entry(frm_debounce)
    ent_debounce.grid(row=1, column=1, padx=(0, 8), sticky=tk.EW)

    debounce_state: dict[str, Any] = {"input_count": 0, "fire_count": 0}
    lbl_debounce_result: ttk.Label = ttk.Label(
        frm_debounce,
        text=_format_debounce_status(debounce_state, "確定結果: 未実行"),
    )
    lbl_debounce_result.grid(row=2, column=0, columnspan=3, pady=(6, 0), sticky=tk.W)

    fws_debouncer_obj: fws_gui_util_tkinter.FwsDebouncer = fws_gui_util_tkinter.FwsDebouncer(
        ent_debounce,
        500,
        partial(
            _on_debounce_executed,
            ent_debounce,
            debounce_state,
            lbl_debounce_result,
            log_callback,
        ),
    )

    btn_cancel_debounce: ttk.Button = ttk.Button(
        frm_debounce,
        text="遅延実行キャンセル (cancel)",
        command=partial(
            _on_cancel_debounce_click,
            fws_debouncer_obj,
            debounce_state,
            lbl_debounce_result,
            log_callback,
        ),
    )
    btn_cancel_debounce.grid(row=1, column=2, sticky=tk.E)

    ent_debounce.bind("<KeyRelease>", fws_debouncer_obj.trigger)
    ent_debounce.bind(
        "<KeyRelease>",
        partial(_on_debounce_key_release, debounce_state, lbl_debounce_result),
        add="+",
    )

    frm_clipboard: ttk.LabelFrame = ttk.LabelFrame(
        frm_root,
        text="クリップボード操作 (copy_to_clipboard / get_clipboard_text)",
        padding=8,
    )
    frm_clipboard.grid(row=3, column=0, pady=(8, 0), sticky=tk.EW)
    frm_clipboard.columnconfigure(1, weight=1)

    lbl_clipboard_input: ttk.Label = ttk.Label(frm_clipboard, text="対象文字列:")
    lbl_clipboard_input.grid(row=0, column=0, padx=(0, 6), sticky=tk.W)

    ent_clipboard: ttk.Entry = ttk.Entry(frm_clipboard)
    ent_clipboard.insert(0, "fws_lib クリップボードテスト")
    ent_clipboard.grid(row=0, column=1, padx=(0, 8), sticky=tk.EW)

    lbl_clipboard_result: ttk.Label = ttk.Label(frm_clipboard, text="結果: 待機中")
    lbl_clipboard_result.grid(row=1, column=0, columnspan=4, pady=(6, 0), sticky=tk.W)

    btn_copy_clipboard: ttk.Button = ttk.Button(
        frm_clipboard,
        text="コピー (copy_to_clipboard)",
        command=partial(
            _on_copy_clipboard_click,
            frm_root,
            ent_clipboard,
            lbl_clipboard_result,
            log_callback,
        ),
    )
    btn_copy_clipboard.grid(row=0, column=2, padx=(0, 6))

    btn_get_clipboard: ttk.Button = ttk.Button(
        frm_clipboard,
        text="取得 (get_clipboard_text)",
        command=partial(
            _on_get_clipboard_click,
            frm_root,
            lbl_clipboard_result,
            log_callback,
        ),
    )
    btn_get_clipboard.grid(row=0, column=3, sticky=tk.E)
