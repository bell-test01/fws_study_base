"""
Summary:
    fws_gui_wgt_listbox_scrolled 単体動作確認デモモジュール。
Description:
    FwsListboxScrolled の縦スクロールバー連動、set_items / get_selected_index、
    クリア、<<ListboxSelect>> 選択検知、および動的再生成による現在テーマの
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
from fws_lib.gui.widgets import fws_gui_wgt_listbox_scrolled
#endregion


#region Public Functions
def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsListboxScrolled の単体動作確認ステージを構築します。
    Description:
        縦スクロールバー付きリストボックス本体およびサンプル投入・選択取得・クリア・
        動的再生成（テーマ反映確認）操作ボタンを配置したデモUIを構築します。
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
    frm_toolbar.grid(row=0, column=0, pady=(0, 6), sticky=tk.EW)

    frm_list_host: ttk.Frame = ttk.Frame(frm_root)
    frm_list_host.grid(row=1, column=0, sticky=tk.NSEW)
    frm_list_host.columnconfigure(0, weight=1)
    frm_list_host.rowconfigure(0, weight=1)

    # 動的再生成後も各ボタンが最新インスタンスを参照できるよう辞書で保持する
    listbox_holder: dict[str, fws_gui_wgt_listbox_scrolled.FwsListboxScrolled] = {
        "current": _create_listbox_scrolled(frm_list_host, log_callback)
    }

    btn_load: ttk.Button = ttk.Button(
        frm_toolbar,
        text="サンプル投入 (set_items)",
        command=partial(_on_load_samples_click, listbox_holder, log_callback),
    )
    btn_load.pack(side=tk.LEFT, padx=(0, 6))

    btn_get_selected: ttk.Button = ttk.Button(
        frm_toolbar,
        text="選択取得 (get_selected_index)",
        command=partial(_on_get_selected_click, listbox_holder, log_callback),
    )
    btn_get_selected.pack(side=tk.LEFT, padx=(0, 6))

    btn_clear: ttk.Button = ttk.Button(
        frm_toolbar,
        text="クリア (set_items([]))",
        command=partial(_on_clear_click, listbox_holder, log_callback),
    )
    btn_clear.pack(side=tk.LEFT, padx=(0, 6))

    btn_recreate: ttk.Button = ttk.Button(
        frm_toolbar,
        text="動的再生成 (テーマ反映確認)",
        command=partial(_on_recreate_click, frm_list_host, listbox_holder, log_callback),
    )
    btn_recreate.pack(side=tk.LEFT)
#endregion


#region Private Functions
def _create_listbox_scrolled(
    frm_list_host: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> fws_gui_wgt_listbox_scrolled.FwsListboxScrolled:
    """
    Summary:
        FwsListboxScrolled を生成・配置し、初期サンプル項目と選択イベントを登録します。
    Description:
        ホストフレーム内へ FwsListboxScrolled を生成して配置し、確認用サンプル項目の投入および
        <<ListboxSelect>> 選択検知ハンドラを登録します。テーマ適用は部品内部に委ねます。
    Args:
        frm_list_host: ttk.Frame - FwsListboxScrolled を配置する親フレーム。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        fws_gui_wgt_listbox_scrolled.FwsListboxScrolled - 生成・初期化済みのインスタンス。
    """
    fws_listbox_scrolled_obj: fws_gui_wgt_listbox_scrolled.FwsListboxScrolled = (
        fws_gui_wgt_listbox_scrolled.FwsListboxScrolled(
            frm_list_host,
            width=40,
            height=10,
        )
    )
    fws_listbox_scrolled_obj.grid(row=0, column=0, sticky=tk.NSEW)
    fws_listbox_scrolled_obj.set_items(_build_sample_items())
    fws_listbox_scrolled_obj.lst_items.bind(
        "<<ListboxSelect>>",
        partial(_on_listbox_select, fws_listbox_scrolled_obj, log_callback),
    )
    return fws_listbox_scrolled_obj


def _build_sample_items() -> list[str]:
    """
    Summary:
        縦スクロール確認用のサンプル項目リストを生成します。
    Description:
        スクロールバーが有効になる件数のサンプル文字列リストを返却します。
    Args:
        なし
    Returns:
        list[str] - サンプル項目文字列リスト（25件）。
    """
    return [f"サンプル項目 {idx:02d}" for idx in range(1, 26)]


def _on_listbox_select(
    fws_listbox_scrolled_obj: fws_gui_wgt_listbox_scrolled.FwsListboxScrolled,
    log_callback: Callable[[str, str], None],
    _event: tk.Event,
) -> None:
    """
    Summary:
        リストボックスの選択変更時に選択中インデックスと値をログ出力します。
    Description:
        get_selected_index() で取得したインデックスと該当項目文字列を記録します。
    Args:
        fws_listbox_scrolled_obj: fws_gui_wgt_listbox_scrolled.FwsListboxScrolled - 対象コンポーネント。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        _event: tk.Event - Tkinter ListboxSelect イベントオブジェクト（未使用）。
    Returns:
        None - 戻り値なし。
    """
    selected_idx: int | None = fws_listbox_scrolled_obj.get_selected_index()
    if selected_idx is None:
        return
    selected_text: str = str(fws_listbox_scrolled_obj.lst_items.get(selected_idx))
    log_callback(
        "FwsListboxScrolled",
        f"<<ListboxSelect>>: index={selected_idx}, text='{selected_text}'",
    )


def _on_load_samples_click(
    listbox_holder: dict[str, fws_gui_wgt_listbox_scrolled.FwsListboxScrolled],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        サンプル項目をリストボックスへ再投入します。
    Description:
        最新インスタンスに対して set_items() を呼び出し、件数をログへ記録します。
    Args:
        listbox_holder: dict[str, fws_gui_wgt_listbox_scrolled.FwsListboxScrolled] - ウィジェット保持辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_listbox_scrolled_obj: fws_gui_wgt_listbox_scrolled.FwsListboxScrolled = (
        listbox_holder["current"]
    )
    sample_items: list[str] = _build_sample_items()
    fws_listbox_scrolled_obj.set_items(sample_items)
    log_callback("FwsListboxScrolled", f"set_items() で {len(sample_items)} 件を投入しました")


def _on_get_selected_click(
    listbox_holder: dict[str, fws_gui_wgt_listbox_scrolled.FwsListboxScrolled],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        現在選択中のインデックスを取得してログ出力します。
    Description:
        最新インスタンスに対して get_selected_index() を実行し、結果を記録します。
    Args:
        listbox_holder: dict[str, fws_gui_wgt_listbox_scrolled.FwsListboxScrolled] - ウィジェット保持辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_listbox_scrolled_obj: fws_gui_wgt_listbox_scrolled.FwsListboxScrolled = (
        listbox_holder["current"]
    )
    selected_idx: int | None = fws_listbox_scrolled_obj.get_selected_index()
    log_callback("FwsListboxScrolled", f"get_selected_index() -> {selected_idx}")


def _on_clear_click(
    listbox_holder: dict[str, fws_gui_wgt_listbox_scrolled.FwsListboxScrolled],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        リストボックスの表示項目をすべて消去します。
    Description:
        最新インスタンスに対して set_items([]) を実行し、操作内容をログへ記録します。
    Args:
        listbox_holder: dict[str, fws_gui_wgt_listbox_scrolled.FwsListboxScrolled] - ウィジェット保持辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    fws_listbox_scrolled_obj: fws_gui_wgt_listbox_scrolled.FwsListboxScrolled = (
        listbox_holder["current"]
    )
    fws_listbox_scrolled_obj.set_items([])
    log_callback("FwsListboxScrolled", "set_items([]) で全項目をクリアしました")


def _on_recreate_click(
    frm_list_host: ttk.Frame,
    listbox_holder: dict[str, fws_gui_wgt_listbox_scrolled.FwsListboxScrolled],
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsListboxScrolled を破棄して再生成し、自動適用されたテーマ配色をログ出力します。
    Description:
        既存インスタンスを destroy() して新規生成し、現在のダークモード状態・背景色・文字色を記録します。
    Args:
        frm_list_host: ttk.Frame - FwsListboxScrolled を配置する親フレーム。
        listbox_holder: dict[str, fws_gui_wgt_listbox_scrolled.FwsListboxScrolled] - ウィジェット保持辞書。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
    Returns:
        None - 戻り値なし。
    """
    listbox_holder["current"].destroy()
    fws_listbox_scrolled_obj: fws_gui_wgt_listbox_scrolled.FwsListboxScrolled = (
        _create_listbox_scrolled(frm_list_host, log_callback)
    )
    listbox_holder["current"] = fws_listbox_scrolled_obj
    is_dark: bool = fws_gui_util_style.is_dark_mode()
    bg_color: str = str(fws_listbox_scrolled_obj.lst_items.cget("background"))
    fg_color: str = str(fws_listbox_scrolled_obj.lst_items.cget("foreground"))
    log_callback(
        "FwsListboxScrolled",
        f"動的再生成完了: is_dark_mode={is_dark}, background={bg_color}, foreground={fg_color}",
    )
#endregion
