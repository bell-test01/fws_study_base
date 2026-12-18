"""
Summary:
    fws_gui_wgt_treeview_editable 単体動作確認デモモジュール。
Description:
    FwsTreeviewEditable の列ヘッダークリックソート・セルダブルクリック編集
    （last_edited_info 更新および未変更時イベント抑止）・
    行ドラッグ並べ替えおよび仮想イベント発火を確認するデモUIを構築します。
Attachment:
    fws_apps/tkinter/fws_dev_preview/docs_fws_dev_preview/implementation_plan.md
Version:
    2.5.0.0
"""

from collections.abc import Callable
from functools import partial
import tkinter as tk
from tkinter import ttk

from fws_lib.gui.widgets import fws_gui_wgt_treeview_editable

_INITIAL_ROWS: tuple[tuple[str, str, str, str], ...] = (
    ("101", "FwsFrameAccordion", "GUI", "92"),
    ("102", "FwsFrameScrolled", "GUI", "88"),
    ("103", "FwsTextResizableScrolled", "GUI", "95"),
    ("104", "FwsTreeviewEditable", "GUI", "99"),
    ("105", "FwsSqlite", "General", "91"),
)


def _on_cell_edited(
    fws_treeview_editable_obj: fws_gui_wgt_treeview_editable.FwsTreeviewEditable,
    edit_state: dict[str, int],
    lbl_edit_count: ttk.Label,
    lbl_last_edit: ttk.Label,
    log_callback: Callable[[str, str], None],
    _event: tk.Event | None = None,
) -> None:
    """
    Summary:
        <<TreeviewCellEdited>> 仮想イベント受信時に last_edited_info と発火回数を表示・記録します。
    Description:
        発火回数カウンタをインクリメントし、fws_treeview_editable_obj.last_edited_info から
        row_id・column・old_value・new_value を取得して表示ラベルとイベントログへ出力します。
    Args:
        fws_treeview_editable_obj: fws_gui_wgt_treeview_editable.FwsTreeviewEditable - 対象編集可能 Treeview。
        edit_state: dict[str, int] - 発火回数を保持する状態辞書。
        lbl_edit_count: ttk.Label - 発火回数表示ラベル。
        lbl_last_edit: ttk.Label - last_edited_info 表示ラベル。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        _event: tk.Event | None - Tkinter 仮想イベントオブジェクト（省略可）。
    Returns:
        None - 戻り値なし。
    """
    edit_state["count"] += 1
    lbl_edit_count.configure(text=f"発火回数: {edit_state['count']}")

    info: dict[str, str] | None = fws_treeview_editable_obj.last_edited_info
    if info is not None:
        detail: str = (
            f"row_id={info['row_id']}, column={info['column']}, "
            f"old_value='{info['old_value']}', new_value='{info['new_value']}'"
        )
    else:
        detail = "なし"

    lbl_last_edit.configure(text=f"直近編集 (last_edited_info): {detail}")
    log_callback("<<TreeviewCellEdited>>", detail)


def _on_row_reordered(
    fws_treeview_editable_obj: fws_gui_wgt_treeview_editable.FwsTreeviewEditable,
    log_callback: Callable[[str, str], None],
    _event: tk.Event | None = None,
) -> None:
    """
    Summary:
        <<TreeviewRowReordered>> 仮想イベント受信時に並び替え後のID順を記録します。
    Description:
        トップレベル全子行の id 列を順に取得し、並び替え後のID列をイベントログへ出力します。
    Args:
        fws_treeview_editable_obj: fws_gui_wgt_treeview_editable.FwsTreeviewEditable - 対象編集可能 Treeview。
        log_callback: Callable[[str, str], None] - イベントログ追記コールバック。
        _event: tk.Event | None - Tkinter 仮想イベントオブジェクト（省略可）。
    Returns:
        None - 戻り値なし。
    """
    ordered_ids: list[str] = [
        str(fws_treeview_editable_obj.set(item_id, "id"))
        for item_id in fws_treeview_editable_obj.get_children("")
    ]
    log_callback("<<TreeviewRowReordered>>", f"現在のID順: {', '.join(ordered_ids)}")


def build_demo(
    parent: ttk.Frame,
    log_callback: Callable[[str, str], None],
) -> None:
    """
    Summary:
        FwsTreeviewEditable の単体動作確認ステージを構築します。
    Description:
        ソート・セル編集・行ドラッグ並べ替えを有効化した FwsTreeviewEditable に初期行を投入し、
        各種仮想イベントを購読するデモUIを構築します。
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
    frm_root.rowconfigure(2, weight=1)

    lbl_guide: ttk.Label = ttk.Label(
        frm_root,
        text=(
            "セルをダブルクリックして編集し Enter / FocusOut で確定します。"
            "値を変えずに確定した場合は <<TreeviewCellEdited>> が発火せず、"
            "変更時のみ last_edited_info が更新されます。"
        ),
    )
    lbl_guide.grid(row=0, column=0, pady=(0, 4), sticky=tk.W)

    frm_status: ttk.Frame = ttk.Frame(frm_root)
    frm_status.grid(row=1, column=0, pady=(0, 8), sticky=tk.EW)
    frm_status.columnconfigure(1, weight=1)

    lbl_edit_count: ttk.Label = ttk.Label(frm_status, text="発火回数: 0")
    lbl_edit_count.grid(row=0, column=0, padx=(0, 12), sticky=tk.W)

    lbl_last_edit: ttk.Label = ttk.Label(
        frm_status,
        text="直近編集 (last_edited_info): なし",
    )
    lbl_last_edit.grid(row=0, column=1, sticky=tk.W)

    fws_treeview_editable_obj: fws_gui_wgt_treeview_editable.FwsTreeviewEditable = (
        fws_gui_wgt_treeview_editable.FwsTreeviewEditable(
            frm_root,
            columns=("id", "name", "category", "score"),
            show="headings",
            editable_columns=("name", "category", "score"),
            enable_sort=True,
            enable_row_drag=True,
            height=8,
        )
    )
    fws_treeview_editable_obj.heading("id", text="ID (編集不可)")
    fws_treeview_editable_obj.heading("name", text="名前 (編集可)")
    fws_treeview_editable_obj.heading("category", text="分類 (編集可)")
    fws_treeview_editable_obj.heading("score", text="スコア (編集可)")
    fws_treeview_editable_obj.column("id", width=100, anchor=tk.CENTER)
    fws_treeview_editable_obj.column("name", width=220, anchor=tk.W)
    fws_treeview_editable_obj.column("category", width=110, anchor=tk.CENTER)
    fws_treeview_editable_obj.column("score", width=110, anchor=tk.E)
    fws_treeview_editable_obj.grid(row=2, column=0, sticky=tk.NSEW)

    row_values: tuple[str, str, str, str]
    for row_values in _INITIAL_ROWS:
        fws_treeview_editable_obj.insert("", tk.END, values=row_values)

    edit_state: dict[str, int] = {"count": 0}
    fws_treeview_editable_obj.bind(
        "<<TreeviewCellEdited>>",
        partial(
            _on_cell_edited,
            fws_treeview_editable_obj,
            edit_state,
            lbl_edit_count,
            lbl_last_edit,
            log_callback,
        ),
    )
    fws_treeview_editable_obj.bind(
        "<<TreeviewRowReordered>>",
        partial(_on_row_reordered, fws_treeview_editable_obj, log_callback),
    )
